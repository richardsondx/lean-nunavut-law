#!/usr/bin/env python3
"""Recover one keyed batch of Nunavut PDF references from official detail pages.

Only the official inventory supplies detail-page URLs. Each fetched page must
expose both its PDF.js source filename and its official public download ID.
The resulting ten-row batch is checked against the inventory before it is
written, so an interrupted or malformed transfer cannot become a checkpoint.
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import subprocess
import time
from urllib.parse import unquote, urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_DIR = ROOT / "data" / "pdf-map"
INVENTORY = ROOT / "data" / "official-inventory.json"


def slug(url: str) -> str:
    return urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]


def fetch_page(url: str) -> str:
    if urlparse(url).hostname != "www.nunavutlegislation.ca":
        raise ValueError(f"non-official detail page: {url}")
    result = subprocess.run(
        ["curl", "--fail", "--location", "--silent", "--show-error", "--max-time", "30", url],
        check=True,
        capture_output=True,
        timeout=35,
    )
    return result.stdout.decode("utf-8", errors="strict")


def pdf_reference(url: str) -> tuple[str, str]:
    page = fetch_page(url)
    download = re.search(r"/file-download/download/public/(\d+)", page)
    viewer = re.search(r"pdf\.js/web/viewer\.html\?file=([^\"'&#]+)", page)
    if not download or not viewer:
        raise ValueError(f"official detail page lacks PDF filename or download ID: {url}")
    pdf_url = html.unescape(unquote(viewer.group(1)))
    if urlparse(pdf_url).hostname != "www.nunavutlegislation.ca":
        raise ValueError(f"unexpected PDF host on official detail page: {pdf_url}")
    filename = urlparse(pdf_url).path.rsplit("/", 1)[-1]
    if not filename.lower().endswith(".pdf"):
        raise ValueError(f"unexpected PDF path on official detail page: {pdf_url}")
    return filename, download.group(1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, required=True, help="next mapping count, e.g. 170")
    args = parser.parse_args()

    instruments = json.loads(INVENTORY.read_text(encoding="utf-8"))["instruments"]
    existing_paths = sorted(MAP_DIR.glob("verified-sample-*.json"))
    existing_rows = [row for path in existing_paths for row in json.loads(path.read_text(encoding="utf-8"))]
    known = {row[0] for row in existing_rows}
    if len(known) != len(existing_rows):
        raise SystemExit("duplicate instrument slug in existing verified batches")
    if args.start != len(known):
        raise SystemExit(f"checkpoint mismatch: requested {args.start}, existing keyed count is {len(known)}")
    out_path = MAP_DIR / f"verified-sample-{args.start:03d}-{args.start + 9:03d}.json"
    if out_path.exists():
        raise SystemExit(f"refusing to overwrite existing checkpoint: {out_path}")

    pending = [item for item in instruments if slug(item["url"]) not in known][:10]
    if len(pending) != 10:
        raise SystemExit(f"expected 10 unmapped instruments; found {len(pending)}")
    rows = []
    for item in pending:
        en_file, en_id = pdf_reference(item["url"])
        time.sleep(0.2)
        fr_file, fr_id = pdf_reference(item["fr"])
        rows.append([
            slug(item["url"]), slug(item["fr"]), en_file, fr_file,
            en_id, fr_id, bool(item.get("inuit")),
        ])
        time.sleep(0.2)

    if len({row[0] for row in rows}) != 10:
        raise SystemExit("new batch contains duplicate English instrument slugs")
    for item, row in zip(pending, rows, strict=True):
        if row[0] != slug(item["url"]) or row[1] != slug(item["fr"]):
            raise SystemExit(f"inventory pairing mismatch: {row[:2]}")
        if not row[2].lower().endswith(".pdf") or not row[3].lower().endswith(".pdf"):
            raise SystemExit(f"missing PDF filename: {row[:4]}")
        if not row[4].isdigit() or not row[5].isdigit():
            raise SystemExit(f"missing public download ID: {row[:6]}")

    out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"path": str(out_path.relative_to(ROOT)), "count": len(rows), "rows": rows}, ensure_ascii=False))


if __name__ == "__main__":
    main()
