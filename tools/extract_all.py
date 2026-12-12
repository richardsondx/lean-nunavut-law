#!/usr/bin/env python3
"""Extract every cached PDF with tools/pdf_extract.py and rebuild the
extraction manifest from the sidecar records on disk.

Extraction failures are recorded in data/pdf-map/extraction-failures.json
with the instrument, language and error. A failure is never treated as an
empty instrument.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_DIR = ROOT / "data" / "pdf-map"


def main() -> None:
    cache = json.loads((MAP_DIR / "cache-manifest.json").read_text(encoding="utf-8"))["records"]
    failures = []
    done = 0
    for rec in cache:
        slug, lang = rec["instrument"], rec["language"]
        out = ROOT / "src-data" / "extracted" / lang / f"{slug}.txt"
        if out.is_file() and out.with_suffix(out.suffix + ".json").is_file():
            done += 1
            continue
        cmd = [sys.executable, str(ROOT / "tools" / "pdf_extract.py"),
               str(ROOT / rec["raw_file"]), "--language", lang,
               "--instrument", slug, "--source-url", rec["detail_page"],
               "--output", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            failures.append({"instrument": slug, "language": lang,
                             "stage": "extraction",
                             "reason": (r.stderr or r.stdout).strip()[:400]})
            print(f"FAIL {slug}:{lang}", flush=True)
        else:
            done += 1
            if done % 100 == 0:
                print(f"extracted {done}", flush=True)
    # rebuild the extraction manifest from sidecars on disk
    records = []
    for rec in cache:
        slug, lang = rec["instrument"], rec["language"]
        out = ROOT / "src-data" / "extracted" / lang / f"{slug}.txt"
        side = out.with_suffix(out.suffix + ".json")
        if side.is_file():
            data = json.loads(side.read_text(encoding="utf-8"))
            data["raw_pdf"] = rec["raw_file"]
            data["extracted_file"] = str(out.relative_to(ROOT))
            records.append(data)
    (MAP_DIR / "extraction-manifest.json").write_text(
        json.dumps({"schema": 1, "records": records}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (MAP_DIR / "extraction-failures.json").write_text(
        json.dumps({"schema": 1, "failures": failures}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps({"extracted_records": len(records), "failures": len(failures)}))


if __name__ == "__main__":
    main()
