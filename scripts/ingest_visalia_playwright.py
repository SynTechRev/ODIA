#!/usr/bin/env python3
"""Visalia CivicPlus agenda ingest via Playwright.

Replaces visalia_ingest.sh (curl-based) which is blocked by Cloudflare JS challenge.
Launches a real Chromium browser session, loads the AgendaCenter search page,
waits for the document links to render, downloads each PDF, and POSTs to the
ODIA webhook at http://127.0.0.1:8000/api/v1/ingest/webhook.

Requires:
    pip install playwright
    python -m playwright install chromium

Usage:
    python -I scripts/ingest_visalia_playwright.py
    python -I scripts/ingest_visalia_playwright.py --dry-run
    python -I scripts/ingest_visalia_playwright.py --limit 20
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import sys
import time
import urllib.parse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print(
        "Playwright not installed. Run: pip install playwright && python -m playwright install chromium"
    )
    sys.exit(1)

import requests  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("ingest_visalia_playwright")

CIVICPLUS_SEARCH_URL = (
    "https://www.visalia.gov/AgendaCenter/Search/"
    "?term=&CIDs=all&startDate=&endDate=&dateRange=&dateSelector="
)
VIEWFILE_PREFIX = "https://www.visalia.gov"
WEBHOOK_URL = "http://127.0.0.1:8000/api/v1/webhook/ingest-and-analyze"
WEBHOOK_HEADER = "x-odia-webhook-token"
JURISDICTION = "visalia"
SCRATCHPAD = Path(REPO_ROOT / "cache" / "visalia_playwright")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def _load_webhook_token() -> str | None:
    env_val = __import__("os").environ.get("ODIA_WEBHOOK_TOKEN", "").strip()
    if env_val:
        return env_val
    token_file = (
        Path(__import__("os").path.expandvars(r"%APPDATA%")) / "ODIA" / "webhook_token"
    )
    if token_file.exists():
        val = token_file.read_text(encoding="utf-8").strip()
        return val or None
    return None


def _extract_viewfile_links(page) -> list[str]:
    links = page.query_selector_all('a[href*="/AgendaCenter/ViewFile/"]')
    seen: dict[str, None] = {}
    for el in links:
        href = el.get_attribute("href") or ""
        if href and href not in seen:
            seen[href] = None
    return [urllib.parse.urljoin(VIEWFILE_PREFIX, href) for href in seen]


def _download_pdf(url: str, session: requests.Session, dest_dir: Path) -> Path | None:
    filename = hashlib.sha1(url.encode()).hexdigest()[:16] + ".pdf"
    dest = dest_dir / filename
    if dest.exists():
        return dest
    try:
        resp = session.get(url, timeout=30, stream=True)
        if resp.status_code != 200:
            logger.warning("HTTP %s for %s", resp.status_code, url)
            return None
        with open(dest, "wb") as f:
            for chunk in resp.iter_content(65536):
                f.write(chunk)
        return dest
    except Exception as exc:
        logger.warning("Download failed %s: %s", url, exc)
        return None


def _post_to_webhook(pdf_path: Path, source_url: str, dry_run: bool) -> dict:
    if dry_run:
        logger.info("[dry-run] Would POST %s", pdf_path.name)
        return {"dry_run": True}
    token = _load_webhook_token()
    headers = {WEBHOOK_HEADER: token} if token else {}
    try:
        with open(pdf_path, "rb") as f:
            resp = requests.post(
                WEBHOOK_URL,
                files={"file": (pdf_path.name, f, "application/pdf")},
                data={"jurisdiction_id": JURISDICTION, "source_url": source_url},
                headers=headers,
                timeout=120,
            )
        return resp.json()
    except Exception as exc:
        logger.warning("Webhook POST failed for %s: %s", pdf_path.name, exc)
        return {"error": str(exc)}


def run(dry_run: bool = False, limit: int | None = None, headless: bool = True) -> None:
    SCRATCHPAD.mkdir(parents=True, exist_ok=True)

    logger.info("Launching Chromium (headless=%s)", headless)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx = browser.new_context(user_agent=USER_AGENT)
        page = ctx.new_page()

        logger.info("Navigating to Visalia AgendaCenter search page")
        page.goto(CIVICPLUS_SEARCH_URL, wait_until="networkidle", timeout=60000)
        time.sleep(2)

        links = _extract_viewfile_links(page)
        logger.info("Found %d ViewFile links", len(links))

        if limit:
            links = links[:limit]

        browser.close()

    if not links:
        logger.warning("No links found. Cloudflare may still be blocking.")
        return

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    seen = 0
    new = 0
    errors = 0

    for i, url in enumerate(links, 1):
        logger.info("[%d/%d] %s", i, len(links), url)
        pdf_path = _download_pdf(url, session, SCRATCHPAD)
        if pdf_path is None:
            errors += 1
            continue

        result = _post_to_webhook(pdf_path, url, dry_run)
        if result.get("already_seen"):
            seen += 1
        elif (
            result.get("dry_run") or result.get("document_id") or result.get("document")
        ):
            new += 1
        else:
            errors += 1
            logger.warning("Unexpected webhook response for %s: %s", url, result)

        time.sleep(0.5)

    logger.info("Done. new=%d already_seen=%d errors=%d", new, seen, errors)


def main() -> int:
    parser = argparse.ArgumentParser(description="Visalia CivicPlus Playwright ingest")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--no-headless", action="store_true", help="Show browser window"
    )
    args = parser.parse_args()
    run(dry_run=args.dry_run, limit=args.limit, headless=not args.no_headless)
    return 0


if __name__ == "__main__":
    sys.exit(main())
