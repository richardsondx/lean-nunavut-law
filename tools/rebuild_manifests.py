#!/usr/bin/env python3
"""Rebuild data/pdf-map/cache-manifest.json from the PDFs on disk.

The batch cache tool keeps its manifest in memory per run. Parallel batch
runs can lose manifest records even though the PDF files landed on disk.
This tool is the repair: it walks the verified PDF map, checks each raw
file on disk, verifies the PDF signature, and records its SHA-256.
Instruments with no file on disk are listed in the failures file with
the stage named, so a later cache pass can fetch exactly those.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_DIR = ROOT / "data" / "pdf-map"


def slug(url: str) -> str:
    return urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    inventory = json.loads((ROOT / "data" / "official-inventory.json")
                           .read_text(encoding="utf-8"))["instruments"]
    by_en = {slug(i["url"]): i for i in inventory}
    rows = []
    for f in sorted(MAP_DIR.glob("verified-sample-*.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))
    records, missing = [], []
    for row in rows:
        en_slug, fr_slug, en_name, fr_name, en_id, fr_id, inuit = row
        item = by_en[en_slug]
        for lang, detail, fname, did in (
                ("en", item["url"], en_name, en_id),
                ("fr", item["fr"], fr_name, fr_id)):
            raw = ROOT / "src-data" / "raw" / lang / f"{en_slug}.pdf"
            if not raw.is_file():
                missing.append({"instrument": en_slug, "language": lang,
                                "stage": "pdf-cache",
                                "reason": "raw PDF not on disk after cache pass"})
                continue
            with raw.open("rb") as fh:
                if fh.read(5) != b"%PDF-":
                    missing.append({"instrument": en_slug, "language": lang,
                                    "stage": "pdf-cache",
                                    "reason": "file on disk lacks PDF signature"})
                    continue
            records.append({
                "instrument": en_slug, "language": lang,
                "detail_page": detail,
                "download_url": f"https://www.nunavutlegislation.ca/{lang}/file-download/download/public/{did}",
                "download_id": did,
                "source_pdf_filename": fname,
                "raw_file": str(raw.relative_to(ROOT)),
                "bytes": raw.stat().st_size,
                "sha256": sha256(raw),
                "retrieved_at": "rebuilt from disk 2026-12-12",
                "inuit_language_version_present": bool(inuit),
            })
    manifest = {"schema": 1, "records": records}
    (MAP_DIR / "cache-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (MAP_DIR / "pdf-cache-failures.json").write_text(
        json.dumps({"schema": 1, "failures": {
            f"{x['instrument']}:{x['language']}": x for x in missing}},
            ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps({"records": len(records), "missing": len(missing)}))


if __name__ == "__main__":
    main()
