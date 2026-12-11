#!/usr/bin/env python3
"""Extract official consolidation PDFs with layout and page boundaries retained.

This stage is deliberately before structure parsing or Lean generation. It never
rewrites source PDFs. It records SHA-256 and the exact pdftotext version/options
beside each UTF-8 extraction. Form-feed page separators are retained.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=pathlib.Path)
    parser.add_argument("--language", required=True, choices=["en", "fr"])
    parser.add_argument("--instrument", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if not args.pdf.is_file():
        raise SystemExit(f"missing raw PDF: {args.pdf}")
    before = sha256(args.pdf)
    with args.pdf.open("rb") as f:
        if f.read(5) != b"%PDF-":
            raise SystemExit(f"not a PDF: {args.pdf}")
    exe = shutil.which("pdftotext")
    info = shutil.which("pdfinfo")
    if not exe or not info:
        raise SystemExit("Poppler tools pdftotext and pdfinfo are required")
    version = subprocess.run([exe, "-v"], capture_output=True, text=True, check=False)
    extracted = subprocess.run(
        [exe, "-enc", "UTF-8", "-layout", str(args.pdf), "-"],
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8", errors="strict")
    pdfinfo = subprocess.run([info, str(args.pdf)], capture_output=True, text=True, check=True).stdout
    page_line = next((line for line in pdfinfo.splitlines() if line.startswith("Pages:")), "Pages: unknown")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(extracted, encoding="utf-8", newline="")
    record = {
        "instrument": args.instrument,
        "language": args.language,
        "source_url": args.source_url,
        "raw_pdf": str(args.pdf),
        "raw_pdf_sha256": before,
        "text_sha256": hashlib.sha256(extracted.encode("utf-8")).hexdigest(),
        "page_count": page_line.partition(":")[2].strip(),
        "extractor": "Poppler pdftotext",
        "extractor_version": (version.stderr or version.stdout).strip(),
        "arguments": ["-enc", "UTF-8", "-layout"],
        "page_separator": "form feed (\\f), retained",
        "syllabics": "not extracted or formalized; source-presence metadata only",
    }
    args.output.with_suffix(args.output.suffix + ".json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if sha256(args.pdf) != before:
        raise SystemExit("raw PDF changed during extraction")


if __name__ == "__main__":
    main()
