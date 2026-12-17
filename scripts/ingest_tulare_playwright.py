#!/usr/bin/env python3
"""Tulare city agendas ingest via Playwright.

The Tulare city agendas portal (tulare.ca.gov) returns 403 Forbidden to
automated HTTP clients due to the Akima anti-bot system. This script uses
a real Chromium browser session to load the page, expand all past agendas,
collect PDF/document links, download each file, and POST to the ODIA webhook.

The portal URL:
    https://www.tulare.ca.gov/government/agendas-staff-reports-minutes-audio-listing/-toggle-allpast

Requires:
    pip install playwright
    python -m playwright install chromium

Usage:
    python -I scripts/ingest_tulare_playwright.py
    python -I scripts/ingest_tulare_playwright.py --dry-run
    python -I scripts/ingest_tulare_playwright.py --limit 20
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import re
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
logger = logging.getLogger("ingest_tulare_playwright")

TULARE_AGENDAS_URL = (
    "https://www.tulare.ca.gov/government/"
    "agendas-staff-reports-minutes-audio-listing/-toggle-allpast"
)
TULARE_BASE = "https://www.tulare.ca.gov"
WEBHOOK_URL = "http://127.0.0.1:8000/api/v1/webhook/ingest-and-analyze"
WEBHOOK_HEADER = "x-odia-webhook-token"
JURISDICTION = "tulare"
SCRATCHPAD = Path(REPO_ROOT / "cache" / "tulare_playwright")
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


_PDF_PATTERN = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
_DOC_EXTENSIONS = (".pdf", ".doc", ".docx")


def _is_document_link(href: str) -> bool:
    lower = href.lower().split("?")[0]
    return any(lower.endswith(ext) for ext in _DOC_EXTENSIONS)


def _extract_document_links(page) -> list[str]:
    all_links = page.query_selector_all("a[href]")
    seen: dict[str, None] = {}
    for el in all_links:
        href = el.get_attribute("href") or ""
        if href and _is_document_link(href) and href not in seen:
            seen[href] = None
    return [urllib.parse.urljoin(TULARE_BASE, href) for href in seen]


def _download_file(url: str, session: requests.Session, dest_dir: Path) -> Path | None:
    ext = Path(url.split("?")[0]).suffix.lower() or ".pdf"
    filename = hashlib.sha1(url.encode()).hexdigest()[:16] + ext
    dest = dest_dir / filename
    if dest.exists():
        return dest
    try:
        resp = session.get(url, timeout=60, stream=True)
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


def _post_to_webhook(file_path: Path, source_url: str, dry_run: bool) -> dict:
    if dry_run:
        logger.info("[dry-run] Would POST %s", file_path.name)
        return {"dry_run": True}
    token = _load_webhook_token()
    headers = {WEBHOOK_HEADER: token} if token else {}
    try:
        mime = (
            "application/pdf"
            if file_path.suffix.lower() == ".pdf"
            else "application/octet-stream"
        )
        with open(file_path, "rb") as f:
            resp = requests.post(
                WEBHOOK_URL,
                files={"file": (file_path.name, f, mime)},
                data={"jurisdiction_id": JURISDICTION, "source_url": source_url},
                headers=headers,
                timeout=120,
            )
        return resp.json()
    except Exception as exc:
        logger.warning("Webhook POST failed for %s: %s", file_path.name, exc)
        return {"error": str(exc)}


def run(dry_run: bool = False, limit: int | None = None, headless: bool = True) -> None:
    SCRATCHPAD.mkdir(parents=True, exist_ok=True)

    logger.info("Launching Chromium (headless=%s)", headless)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx = browser.new_context(user_agent=USER_AGENT)
        page = ctx.new_page()

        logger.info("Navigating to Tulare city agendas portal")
        try:
            page.goto(TULARE_AGENDAS_URL, wait_until="networkidle", timeout=60000)
        except Exception as exc:
            logger.warning("Timeout or error loading page: %s", exc)
            logger.info("Attempting to continue with partial page load")

        time.sleep(3)

        # Try to click any "expand all" or "show past" toggle elements
        for selector in [
            '[class*="toggle"]',
            '[class*="expand"]',
            'button:has-text("Past")',
            'button:has-text("All")',
            'a:has-text("All Past")',
        ]:
            try:
                els = page.query_selector_all(selector)
                for el in els[:3]:
                    el.click()
                    time.sleep(0.5)
            except Exception:
                pass

        time.sleep(2)

        links = _extract_document_links(page)
        logger.info("Found %d document links", len(links))

        if limit:
            links = links[:limit]

        browser.close()

    if not links:
        logger.warning(
            "No document links found. The portal may still be blocking "
            "automated access (Akima anti-bot system). "
            "Consider using --no-headless to debug visually, or collect manually."
        )
        return

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    seen = 0
    new = 0
    errors = 0

    for i, url in enumerate(links, 1):
        logger.info("[%d/%d] %s", i, len(links), url)
        file_path = _download_file(url, session, SCRATCHPAD)
        if file_path is None:
            errors += 1
            continue

        result = _post_to_webhook(file_path, url, dry_run)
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
    parser = argparse.ArgumentParser(
        description="Tulare city agendas Playwright ingest"
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--no-headless", action="store_true", help="Show browser window for debugging"
    )
    args = parser.parse_args()
    run(dry_run=args.dry_run, limit=args.limit, headless=not args.no_headless)
    return 0


if __name__ == "__main__":
    sys.exit(main())
