#!/usr/bin/env python3
"""Cache untouched official PDFs named by one verified source-map batch."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import tempfile
import time
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "data" / "official-inventory.json"
MANIFEST = ROOT / "data" / "pdf-map" / "cache-manifest.json"
FAILURES = ROOT / "data" / "pdf-map" / "pdf-cache-failures.json"
RAW = ROOT / "src-data" / "raw"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_json(path: pathlib.Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def download(url: str) -> bytes:
    last_error = "unknown download error"
    for attempt in range(3):
        with tempfile.TemporaryDirectory() as temp_dir:
            headers_path = pathlib.Path(temp_dir) / "headers.txt"
            try:
                result = subprocess.run(
                    ["curl", "--fail", "--location", "--silent", "--show-error", "--max-time", "30", "--dump-header", str(headers_path), url],
                    check=True,
                    capture_output=True,
                    timeout=35,
                )
                data = result.stdout
                if not data.startswith(b"%PDF-"):
                    raise ValueError(f"download did not return a PDF signature: {url}")
                return data
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                detail = getattr(exc, "stderr", b"") or b""
                if isinstance(detail, bytes):
                    detail = detail.decode("utf-8", errors="replace").strip()
                header_text = headers_path.read_text(encoding="latin-1") if headers_path.exists() else ""
                status_codes = re.findall(r"(?im)^HTTP/[^ ]+\s+(\d{3})", header_text)
                retry_after = re.findall(r"(?im)^Retry-After:\s*([^\r\n]+)", header_text)
                if (status_codes and status_codes[-1] == "429") or "429" in detail:
                    raise RuntimeError(f"official download returned HTTP 429; Retry-After={retry_after[-1].strip() if retry_after else 'not provided'}: {url}") from exc
                last_error = detail or str(exc)
                if attempt < 2:
                    time.sleep(2 * (2**attempt))
    raise RuntimeError(f"official PDF download failed after 3 attempts: {last_error}; {url}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=pathlib.Path, required=True, help="verified 10-row map JSON")
    args = parser.parse_args()
    batch = args.batch if args.batch.is_absolute() else ROOT / args.batch
    rows = json.loads(batch.read_text(encoding="utf-8"))
    if not rows or len(rows) > 10:
        raise SystemExit("a cache run must name a non-empty batch of at most 10 instruments")
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))["instruments"]
    by_en = {item["url"].rstrip("/").rsplit("/", 1)[-1]: item for item in inventory}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"schema": 1, "records": []}
    failures = json.loads(FAILURES.read_text(encoding="utf-8")) if FAILURES.exists() else {"schema": 1, "failures": {}}
    records = manifest["records"]
    known = {(record["instrument"], record["language"]) for record in records}

    for row in rows:
        en_slug, fr_slug, en_name, fr_name, en_id, fr_id, inuit = row
        item = by_en.get(en_slug)
        if not item or item["fr"].rstrip("/").rsplit("/", 1)[-1] != fr_slug:
            raise SystemExit(f"batch row does not match the official inventory: {en_slug}")
        for language, detail, filename, download_id in (
            ("en", item["url"], en_name, en_id),
            ("fr", item["fr"], fr_name, fr_id),
        ):
            key = (en_slug, language)
            if key in known:
                continue
            parsed = urlparse(detail)
            if parsed.hostname != "www.nunavutlegislation.ca" or not download_id.isdigit():
                raise SystemExit(f"unsafe or malformed official download reference: {detail}")
            endpoint = f"https://www.nunavutlegislation.ca/{language}/file-download/download/public/{download_id}"
            try:
                data = download(endpoint)
            except RuntimeError as exc:
                failure = {"detail_page": detail, "download_url": endpoint, "error": str(exc)}
                if "HTTP 429" in str(exc):
                    failure["retry_after"] = "not provided; conservative 30-minute cooldown"
                    failure["retry_after_until"] = (
                        datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=30)
                    ).isoformat()
                failures["failures"][f"{en_slug}:{language}"] = failure
                atomic_json(FAILURES, failures)
                raise SystemExit(f"cached batch stopped at {en_slug}:{language}; see {FAILURES.relative_to(ROOT)}") from exc
            destination = RAW / language / f"{en_slug}.pdf"
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if sha256(destination.read_bytes()) != sha256(data):
                    raise SystemExit(f"refusing to overwrite different raw PDF: {destination}")
            else:
                temp = destination.with_suffix(".pdf.part")
                temp.write_bytes(data)
                temp.replace(destination)
            records.append({
                "instrument": en_slug,
                "language": language,
                "detail_page": detail,
                "download_url": endpoint,
                "download_id": download_id,
                "source_pdf_filename": filename,
                "raw_file": str(destination.relative_to(ROOT)),
                "bytes": len(data),
                "sha256": sha256(data),
                "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "inuit_language_version_present": bool(inuit),
            })
            known.add(key)
            failures["failures"].pop(f"{en_slug}:{language}", None)
            atomic_json(MANIFEST, manifest)
            atomic_json(FAILURES, failures)
            print(f"cached {en_slug}:{language} ({len(data)} bytes)", flush=True)
            time.sleep(3)

    print(json.dumps({"batch": batch.name, "records_cached_total": len(records), "failure_count": len(failures["failures"])}))


if __name__ == "__main__":
    main()
