#!/usr/bin/env python3
"""Run the layout-preserving PDF extractor over one cached map batch."""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_DIR = ROOT / "data" / "pdf-map"
CACHE_MANIFEST = MAP_DIR / "cache-manifest.json"
EXTRACTION_MANIFEST = MAP_DIR / "extraction-manifest.json"


def atomic_json(path: pathlib.Path, value: object) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=pathlib.Path, required=True)
    args = parser.parse_args()
    batch_path = args.batch if args.batch.is_absolute() else ROOT / args.batch
    rows = json.loads(batch_path.read_text(encoding="utf-8"))
    instruments = {row[0]: row for row in rows}
    cached = json.loads(CACHE_MANIFEST.read_text(encoding="utf-8"))["records"]
    selected = [record for record in cached if record["instrument"] in instruments]
    if len(selected) != 2 * len(instruments):
        raise SystemExit(f"expected two cached languages per instrument; got {len(selected)} for {len(instruments)} instruments")
    data = json.loads(EXTRACTION_MANIFEST.read_text(encoding="utf-8")) if EXTRACTION_MANIFEST.exists() else {"schema": 1, "records": []}
    records = data["records"]
    known = {(record["instrument"], record["language"]) for record in records}
    for source in selected:
        key = (source["instrument"], source["language"])
        output = ROOT / "src-data" / "extracted" / source["language"] / f"{source['instrument']}.txt"
        if key not in known or not output.is_file():
            command = [
                "python3", str(ROOT / "tools" / "pdf_extract.py"), str(ROOT / source["raw_file"]),
                "--language", source["language"], "--instrument", source["instrument"],
                "--source-url", source["detail_page"], "--output", str(output),
            ]
            subprocess.run(command, cwd=ROOT, check=True)
        sidecar = json.loads(output.with_suffix(output.suffix + ".json").read_text(encoding="utf-8"))
        manifest_record = {**sidecar, "extracted_file": str(output.relative_to(ROOT))}
        if key in known:
            records[:] = [r for r in records if (r["instrument"], r["language"]) != key]
        records.append(manifest_record)
        known.add(key)
        atomic_json(EXTRACTION_MANIFEST, data)
        print(f"extracted {source['instrument']}:{source['language']} ({sidecar['page_count']} pages)", flush=True)
    pairs = {(r["instrument"], r["language"]) for r in records}
    missing = [(slug, lang) for slug in instruments for lang in ("en", "fr") if (slug, lang) not in pairs]
    if missing:
        raise SystemExit(f"extraction manifest is missing records: {missing[:5]}")
    print(json.dumps({"batch": batch_path.name, "instrument_count": len(instruments), "extraction_records": len(records)}))


if __name__ == "__main__":
    main()
