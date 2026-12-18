#!/usr/bin/env python3
"""Batch ingest Tulare corpus from local disk.

Walks a local directory of PDF files (manually collected), POSTs each to the
ODIA webhook, and reports new/already_seen/errors.

Usage:
    python -I scripts/ingest_tulare_local.py --source "D:\\ODIA_V2_NEW\\O.D.I.A\\Tulare"
    python -I scripts/ingest_tulare_local.py --source "D:\\..." --dry-run
    python -I scripts/ingest_tulare_local.py --source "D:\\..." --limit 20
"""

from __future__ import annotations

import argparse
import logging
import os
import time
from pathlib import Path

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("ingest_tulare_local")

WEBHOOK_URL = "http://127.0.0.1:8000/api/v1/webhook/ingest-and-analyze"
WEBHOOK_HEADER = "x-odia-webhook-token"
JURISDICTION = "tulare"
SUPPORTED_EXTENSIONS = {".pdf", ".doc", ".docx"}


def _load_webhook_token() -> str | None:
    env_val = os.environ.get("ODIA_WEBHOOK_TOKEN", "").strip()
    if env_val:
        return env_val
    token_file = Path(os.path.expandvars(r"%APPDATA%")) / "ODIA" / "webhook_token"
    if token_file.exists():
        val = token_file.read_text(encoding="utf-8").strip()
        return val or None
    return None


def _post_to_webhook(file_path: Path, dry_run: bool, headers: dict) -> dict:
    if dry_run:
        logger.info("[dry-run] Would POST %s", file_path.name)
        return {"dry_run": True}
    mime = (
        "application/pdf"
        if file_path.suffix.lower() == ".pdf"
        else "application/octet-stream"
    )
    try:
        with open(file_path, "rb") as f:
            resp = requests.post(
                WEBHOOK_URL,
                files={"file": (file_path.name, f, mime)},
                data={"jurisdiction_id": JURISDICTION, "source_url": str(file_path)},
                headers=headers,
                timeout=120,
            )
        return resp.json()
    except Exception as exc:
        logger.warning("Webhook POST failed for %s: %s", file_path.name, exc)
        return {"error": str(exc)}


def run(
    source_dir: Path,
    dry_run: bool = False,
    limit: int | None = None,
) -> None:
    if not source_dir.is_dir():
        logger.error("Source directory not found: %s", source_dir)
        return

    all_files = sorted(
        p for p in source_dir.rglob("*") if p.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    logger.info("Found %d files in %s", len(all_files), source_dir)

    if limit:
        all_files = all_files[:limit]

    token = _load_webhook_token()
    if not token:
        logger.warning("No webhook token found -- requests will likely return 401")
    headers = {WEBHOOK_HEADER: token} if token else {}

    seen = 0
    new = 0
    errors = 0

    for i, file_path in enumerate(all_files, 1):
        if i % 50 == 0 or i == 1:
            logger.info("[%d/%d] %s", i, len(all_files), file_path.name)
        result = _post_to_webhook(file_path, dry_run, headers)
        if result.get("already_seen"):
            seen += 1
        elif (
            result.get("dry_run") or result.get("document_id") or result.get("document")
        ):
            new += 1
        else:
            errors += 1
            logger.warning("Unexpected response for %s: %s", file_path.name, result)

        time.sleep(0.1)

    logger.info("Done. new=%d already_seen=%d errors=%d", new, seen, errors)


def main() -> int:
    parser = argparse.ArgumentParser(description="Tulare local disk batch ingest")
    parser.add_argument(
        "--source",
        required=True,
        type=Path,
        help="Path to directory containing Tulare PDF files",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    run(source_dir=args.source, dry_run=args.dry_run, limit=args.limit)
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
