"""Tulare County public document harvester (v3 -- Drupal 10).

Previous versions scraped the Questys CMX portal (publicdocs.co.tulare.ca.us),
which permanently redirected to tularecounty.ca.gov (Drupal 10) in late 2026.

Strategy:
1. Crawl BOS meetings, probation, and other accountability-relevant pages on
   tularecounty.ca.gov, following pagination and meeting-detail links up to
   CRAWL_DEPTH. Collect every direct PDF / DOC / DOCX URL found.
2. Run keyword searches via the Drupal site search endpoint to surface docs
   linked from pages outside the crawl graph.
3. Output a manifest of unique document URLs compatible with
   _questys_local_ingest.py (integer-keyed for resume compatibility; each
   entry gains a 'url' field for the actual download URL).

Run-time: ~10-20 minutes depending on how many meeting-detail pages exist.

Usage:
  python _questys_harvest.py                              # BOS harvest
  python _questys_harvest.py --output _questys_tcpd_ids.json  # TCPD harvest
  python _questys_harvest.py --debug                     # single-page dump
"""

import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from curl_cffi import requests

UA = "chrome131"
BASE = "https://tularecounty.ca.gov"

# Crawl targets: (url, max_depth).
# Depth 1 = crawl the entry page only.
# Depth 2 = also follow links from that page one level deeper.
# Depth 3 = follow links two levels deeper (useful for year-indexed meeting lists).
CRAWL_TARGETS = [
    (BASE + "/board/board-of-supervisors-meetings", 3),
    (BASE + "/probation/", 2),
    (BASE + "/probation", 2),
    (BASE + "/hhs/", 1),  # Health & Human Services (AB 109 / realignment)
    (BASE + "/sheriff/", 1),
    (BASE + "/resource-management/", 1),
]

# Drupal site-search URL patterns tried in order; first one that returns
# document links is used for all keyword queries.
_SEARCH_CANDIDATES = [
    BASE + "/search/node?keys={q}",
    BASE + "/search?keys={q}",
    BASE + "/board/search?keys={q}",
]

# File extensions to collect.
DOC_EXTS = {".pdf", ".doc", ".docx", ".tif", ".tiff"}

# Keyword queries for the site-search phase.
# Biased toward probation / TCPD accountability vocabulary.
QUERIES = [
    # Probation / TCPD department terms
    "probation",
    "juvenile",
    "probation department",
    "TCPD",
    "AB 109",
    "realignment",
    "CCP",
    "JJDPC",
    "MJJCC",
    "community corrections",
    "youth",
    "supervision",
    "case management",
    "reentry",
    "electronic monitoring",
    "GPS monitoring",
    "surveillance equipment",
    "Flock",
    "Axon",
    "body camera",
    "grant",
    "JAG",
    "COPS",
    "SLESA",
    "Title II",
    "Title V",
    "JJDP",
    "Byrne",
    "probationer",
    "parolee",
    "detainee",
    "youth offender",
    "diversion",
    "ALPR",
    "license plate",
    "biometric",
    "facial recognition",
    # Document-type keywords
    "agenda",
    "minutes",
    "resolution",
    "ordinance",
    "staff report",
    "memorandum",
    "packet",
    "exhibit",
    "contract",
    "agreement",
    "amendment",
    "RFP",
    "bid",
    "award",
    "purchase",
    "allocation",
    "appropriation",
    "budget",
    "fiscal",
    "expenditure",
    "public hearing",
    "PSA",
    "consent",
    # Body-of-government keywords
    "board",
    "supervisor",
    "BOS",
    # Year anchors
    "2025",
    "2024",
    "2023",
    "2022",
    "2021",
    "2020",
    "2019",
    "2018",
    "2017",
    "2016",
    "2015",
    "2014",
    "2013",
    "2012",
    "2011",
    "2010",
    "2009",
    "2008",
    "2007",
    "2006",
    # Department / function
    "settlement",
    "litigation",
    "personnel",
    "salary",
    "pension",
]


def _is_doc_url(href: str) -> bool:
    """True iff href points to a downloadable document we want."""
    low = href.lower().split("?")[0]
    return any(low.endswith(ext) for ext in DOC_EXTS)


def _is_internal_link(href: str) -> bool:
    """True iff href is an internal tularecounty.ca.gov page worth following."""
    if not href:
        return False
    parsed = urlparse(href)
    if parsed.scheme and parsed.scheme not in ("http", "https"):
        return False
    host = parsed.netloc
    if host and "tularecounty.ca.gov" not in host:
        return False
    path = parsed.path.lower()
    # Skip obviously unrelated sections
    skip_prefixes = ("/en/", "/es/", "/tl/", "/pt/", "/zh-hans/", "/vi/")
    if any(path.startswith(p) for p in skip_prefixes):
        return False
    # Skip mailto, tel, anchors, JS
    if href.startswith(("#", "mailto:", "tel:", "javascript:")):
        return False
    return True


def _extract_doc_links(soup: BeautifulSoup, page_url: str) -> list[str]:
    """Return absolute URLs of all document files linked from this page."""
    found = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        abs_url = urljoin(page_url, href)
        if _is_doc_url(abs_url):
            found.append(abs_url)
    return found


def _extract_child_links(soup: BeautifulSoup, page_url: str) -> list[str]:
    """Return absolute internal page URLs worth crawling deeper."""
    found = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not _is_internal_link(href):
            continue
        abs_url = urljoin(page_url, href)
        # Drop fragment-only
        abs_url = abs_url.split("#")[0]
        if abs_url and abs_url != page_url:
            found.append(abs_url)
    # Drupal pagination: also look for ?page=N links
    pager_pages = []
    for tag in soup.find_all("a", href=True):
        m = re.search(r"[?&]page=(\d+)", tag["href"])
        if m:
            pager_pages.append(urljoin(page_url, tag["href"]).split("#")[0])
    return found + pager_pages


def _crawl(  # noqa: C901
    sess: "requests.Session",
    start_url: str,
    max_depth: int,
    catalog: dict,
    visited: set,
    *,
    debug: bool = False,
    debug_done: list,
) -> None:
    """BFS crawl from start_url up to max_depth, collecting document URLs."""
    queue = [(start_url, 0)]
    while queue:
        url, depth = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        try:
            r = sess.get(url, timeout=30, allow_redirects=True)
        except Exception as exc:
            print(f"  [crawl] FAILED {url[:80]}: {exc}")
            continue

        if r.status_code != 200:
            print(f"  [crawl] {r.status_code} {url[:80]}")
            continue

        soup = BeautifulSoup(r.text, "html.parser")

        if debug and not debug_done:
            debug_done.append(True)
            print("\n=== DEBUG: first crawl response ===")
            print(f"  URL    : {url}")
            print(f"  Final  : {r.url}")
            print(f"  Status : {r.status_code}")
            print("\n--- first 2000 chars ---")
            print(r.text[:2000])
            print("--- end debug ---\n")
            sys.stdout.flush()

        # Collect document links from this page
        doc_links = _extract_doc_links(soup, r.url)
        new_docs = 0
        for doc_url in doc_links:
            # Use URL path as key to deduplicate
            key = doc_url.lower().split("?")[0]
            if key not in catalog:
                fn = doc_url.split("/")[-1].split("?")[0]
                ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
                catalog[key] = {
                    "url": doc_url,
                    "filename": fn,
                    "ext": ext,
                    "found_via": [f"crawl:{urlparse(url).path[:40]}"],
                    "page_url": url,
                }
                new_docs += 1

        print(
            f"  [crawl d={depth}] {url[:80]:<80}  "
            f"docs={len(doc_links)} new={new_docs} total={len(catalog)}"
        )

        # Enqueue child pages if depth allows
        if depth < max_depth:
            child_links = _extract_child_links(soup, r.url)
            for child in child_links:
                if child not in visited:
                    queue.append((child, depth + 1))

        time.sleep(0.5)


def _discover_search_endpoint(sess: "requests.Session") -> str | None:
    """Try known Drupal search URL patterns; return the first that works."""
    for pattern in _SEARCH_CANDIDATES:
        try:
            test_url = pattern.format(q="agenda")
            r = sess.get(test_url, timeout=20)
            if r.status_code == 200 and len(r.text) > 500:
                # Check if it looks like search results (has links)
                soup = BeautifulSoup(r.text, "html.parser")
                if soup.find("a"):
                    return pattern
        except Exception:
            continue
    return None


def _run_search(
    sess: "requests.Session",
    endpoint_pattern: str,
    q: str,
    catalog: dict,
) -> int:
    """Run one keyword search and collect any new document links."""
    url = endpoint_pattern.format(q=q.replace(" ", "+"))
    try:
        r = sess.get(url, timeout=30)
        if r.status_code != 200:
            return 0
        soup = BeautifulSoup(r.text, "html.parser")
        doc_links = _extract_doc_links(soup, r.url)
        # Also follow result-page links one level (search result snippets often
        # link to detail pages, not directly to PDFs)
        result_links = []
        for tag in soup.find_all("a", href=True):
            href = urljoin(r.url, tag["href"]).split("#")[0]
            if _is_internal_link(href) and href not in {BASE, r.url}:
                result_links.append(href)
        for page_url in result_links[:20]:  # limit follow-depth
            try:
                rp = sess.get(page_url, timeout=20)
                if rp.status_code == 200:
                    sp = BeautifulSoup(rp.text, "html.parser")
                    doc_links += _extract_doc_links(sp, rp.url)
            except Exception:
                pass
            time.sleep(0.3)

        new_count = 0
        for doc_url in doc_links:
            key = doc_url.lower().split("?")[0]
            if key not in catalog:
                fn = doc_url.split("/")[-1].split("?")[0]
                ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
                catalog[key] = {
                    "url": doc_url,
                    "filename": fn,
                    "ext": ext,
                    "found_via": [f"search:{q}"],
                    "page_url": url,
                }
                new_count += 1
        return new_count
    except Exception as exc:
        print(f"  [search] q={q!r} FAILED: {exc}")
        return 0


def harvest(*, debug: bool = False) -> dict:
    """Crawl tularecounty.ca.gov and return URL-keyed document catalog."""
    sess = requests.Session(impersonate=UA)
    catalog: dict[str, dict] = {}
    visited: set[str] = set()
    debug_done: list = []

    print("--- Phase 1: crawl entry points ---")
    for entry_url, max_depth in CRAWL_TARGETS:
        _crawl(
            sess,
            entry_url,
            max_depth,
            catalog,
            visited,
            debug=debug,
            debug_done=debug_done,
        )
        if debug and debug_done:
            # Debug mode: one page dump then stop
            break

    if debug and debug_done:
        return catalog

    print(f"\n--- Phase 2: keyword search ({len(QUERIES)} queries) ---")
    endpoint = _discover_search_endpoint(sess)
    if endpoint:
        print(f"  search endpoint: {endpoint.format(q='...')}")
        for i, q in enumerate(QUERIES):
            new = _run_search(sess, endpoint, q, catalog)
            print(
                f"  [{i+1:>3}/{len(QUERIES)}] q={q!r:<28} +{new} new "
                f"({len(catalog)} total)"
            )
            time.sleep(0.6)
    else:
        print("  no Drupal search endpoint found -- Phase 2 skipped")

    return catalog


if __name__ == "__main__":
    import argparse
    from collections import Counter

    parser = argparse.ArgumentParser(
        description="Tulare County Drupal document harvester"
    )
    parser.add_argument(
        "--output",
        default="_questys_harvested_ids.json",
        help=(
            "Output JSON path "
            "(default: _questys_harvested_ids.json; "
            "use _questys_tcpd_ids.json for the TCPD probation run)"
        ),
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help=(
            "Dump the first crawled page response and exit. "
            "Use to verify the portal is reachable and inspect the HTML structure."
        ),
    )
    args = parser.parse_args()

    print(
        f"=== Tulare County document harvest ({len(CRAWL_TARGETS)} crawl targets, "
        f"{len(QUERIES)} keyword queries) ===\n"
    )
    if args.debug:
        print("(debug mode: will dump first page and exit)\n")

    catalog = harvest(debug=args.debug)

    if args.debug:
        print(
            f"\nDebug dump complete. {len(catalog)} docs found so far. "
            "Re-run without --debug for the full harvest."
        )
        raise SystemExit(0)

    # Re-key catalog as integers for resume-compatibility with the ingest log
    int_catalog: dict[str, dict] = {}
    for idx, (_key, meta) in enumerate(catalog.items(), start=1):
        int_catalog[str(idx)] = meta

    out = {
        "harvested_at_unix": int(time.time()),
        "query_count": len(QUERIES),
        "crawl_target_count": len(CRAWL_TARGETS),
        "total_unique_ids": len(int_catalog),
        "ids": int_catalog,
    }
    Path(args.output).write_text(json.dumps(out, indent=2), encoding="utf-8")

    ext_dist = Counter(meta["ext"] or "(unknown)" for meta in int_catalog.values())
    print("\n=== summary ===")
    print(f"  unique docs : {len(int_catalog)}")
    print("  by extension:")
    for ext, c in ext_dist.most_common(10):
        print(f"    {ext:<12} {c}")
    print(f"\n  saved to {args.output}")
