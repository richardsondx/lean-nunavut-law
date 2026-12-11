#!/usr/bin/env python3
"""Recover one keyed batch of Nunavut PDF references from official detail pages.

Only the official inventory supplies detail-page URLs. Each fetched page must
expose both its PDF.js source filename and its official public download ID.
The resulting ten-row batch is checked against the inventory before it is
written, so an interrupted or malformed transfer cannot become a checkpoint.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import pathlib
import re
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import unquote, urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_DIR = ROOT / "data" / "pdf-map"
INVENTORY = ROOT / "data" / "official-inventory.json"


def slug(url: str) -> str:
    return urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]


def fetch_page(url: str) -> str:
    if urlparse(url).hostname != "www.nunavutlegislation.ca":
        raise ValueError(f"non-official detail page: {url}")
    last_error = "unknown fetch error"
    for attempt in range(3):
        with tempfile.TemporaryDirectory() as temp_dir:
            headers_path = pathlib.Path(temp_dir) / "headers.txt"
            try:
                result = subprocess.run(
                    ["curl", "--fail", "--location", "--silent", "--show-error", "--max-time", "8", "--dump-header", str(headers_path), url],
                    check=True,
                    capture_output=True,
                    timeout=10,
                )
                return result.stdout.decode("utf-8", errors="strict")
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, UnicodeDecodeError) as exc:
                detail = getattr(exc, "stderr", b"") or b""
                if isinstance(detail, bytes):
                    detail = detail.decode("utf-8", errors="replace").strip()
                header_text = headers_path.read_text(encoding="latin-1") if headers_path.exists() else ""
                retry_after = re.findall(r"(?im)^Retry-After:\s*([^\r\n]+)", header_text)
                status_codes = re.findall(r"(?im)^HTTP/[^ ]+\s+(\d{3})", header_text)
                status = status_codes[-1] if status_codes else ""
                if status == "429" or "429" in detail:
                    wait = retry_after[-1].strip() if retry_after else "not provided; defer at least 30 minutes"
                    raise RuntimeError(f"official source HTTP 429; Retry-After={wait}: {url}") from exc
                last_error = detail or str(exc)
                if attempt < 2:
                    time.sleep(2.0 * (2**attempt))
    raise RuntimeError(f"failed after 3 attempts: {last_error}")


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
    parser.add_argument("--retry-failures", action="store_true", help="retry keyed entries in recovery-failures.json")
    args = parser.parse_args()

    instruments = json.loads(INVENTORY.read_text(encoding="utf-8"))["instruments"]
    existing_paths = sorted(MAP_DIR.glob("verified-sample-*.json"))
    existing_rows = [row for path in existing_paths for row in json.loads(path.read_text(encoding="utf-8"))]
    known = {row[0] for row in existing_rows}
    if len(known) != len(existing_rows):
        raise SystemExit("duplicate instrument slug in existing verified batches")
    if args.start != len(known):
        raise SystemExit(f"checkpoint mismatch: requested {args.start}, existing keyed count is {len(known)}")
    failures_path = MAP_DIR / "recovery-failures.json"
    failure_doc = json.loads(failures_path.read_text(encoding="utf-8")) if failures_path.exists() else {"schema": 1, "failures": {}}
    failures: dict[str, dict[str, dict[str, str]]] = failure_doc.setdefault("failures", {})
    if args.retry_failures:
        pending = [item for item in instruments if slug(item["url"]) in failures and slug(item["url"]) not in known]
    else:
        pending = [item for item in instruments if slug(item["url"]) not in known and slug(item["url"]) not in failures]
    pending = pending[:10]
    if not pending:
        raise SystemExit("no eligible instruments remain for this mode")

    rows = []
    for item in pending:
        key = slug(item["url"])
        existing_failure = failures.get(key, {})
        cooldowns = [
            value.get("retry_after_until")
            for value in existing_failure.values()
            if value.get("retry_after_until")
        ]
        if args.retry_failures and cooldowns:
            try:
                latest_cooldown = max(datetime.fromisoformat(value) for value in cooldowns)
            except ValueError:
                latest_cooldown = None
            if latest_cooldown and datetime.now(timezone.utc) < latest_cooldown:
                continue
        refs = []
        failed = False
        for language, source_url in (("en", item["url"]), ("fr", item["fr"])):
            try:
                refs.append(pdf_reference(source_url))
            except (RuntimeError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                failure = {"source_url": source_url, "error": str(exc)}
                if "HTTP 429" in str(exc):
                    match = re.search(r"Retry-After=([^:]+):", str(exc))
                    raw_wait = match.group(1).strip() if match else ""
                    if raw_wait.isdigit():
                        until = datetime.now(timezone.utc) + timedelta(seconds=int(raw_wait))
                    else:
                        try:
                            until = parsedate_to_datetime(raw_wait).astimezone(timezone.utc)
                        except (TypeError, ValueError, OverflowError):
                            until = datetime.now(timezone.utc) + timedelta(minutes=30)
                    failure["retry_after"] = raw_wait or "not provided"
                    failure["retry_after_until"] = until.isoformat()
                failures.setdefault(key, {})[language] = failure
                failure_doc["updated_at"] = datetime.now(timezone.utc).date().isoformat()
                failures_path.write_text(json.dumps(failure_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                failed = True
                break
            finally:
                time.sleep(3.0)
        if failed:
            continue
        rows.append([
            key, slug(item["fr"]), refs[0][0], refs[1][0],
            refs[0][1], refs[1][1], bool(item.get("inuit")),
        ])
        failures.pop(key, None)
        failure_doc["updated_at"] = datetime.now(timezone.utc).date().isoformat()
        failures_path.write_text(json.dumps(failure_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not args.retry_failures and len(rows) == 10:
            break
        time.sleep(3.0)

    if len({row[0] for row in rows}) != len(rows):
        raise SystemExit("new batch contains duplicate English instrument slugs")
    item_by_slug = {slug(item["url"]): item for item in instruments}
    for row in rows:
        item = item_by_slug[row[0]]
        if row[0] != slug(item["url"]) or row[1] != slug(item["fr"]):
            raise SystemExit(f"inventory pairing mismatch: {row[:2]}")
        if not row[2].lower().endswith(".pdf") or not row[3].lower().endswith(".pdf"):
            raise SystemExit(f"missing PDF filename: {row[:4]}")
        if not row[4].isdigit() or not row[5].isdigit():
            raise SystemExit(f"missing public download ID: {row[:6]}")

    if not rows:
        print(json.dumps({"count": 0, "unresolved_failures": failures}, ensure_ascii=False))
        return
    out_path = MAP_DIR / f"verified-sample-{args.start:03d}-{args.start + len(rows) - 1:03d}.json"
    if out_path.exists():
        raise SystemExit(f"refusing to overwrite existing checkpoint: {out_path}")
    out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"path": str(out_path.relative_to(ROOT)), "count": len(rows), "rows": rows, "unresolved_failure_count": len(failures)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
