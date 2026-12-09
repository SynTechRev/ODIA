"""CourtListener treatment signals scraper.

Fetches citation treatment signals for ODIA corpus cases from CourtListener API.
Runs daily.  Outputs one JSON record per treatment signal to
data/scraped/courtlistener/.

This scraper extends the existing CourtListener harvest in
scripts/build_courtlistener_corpus.py by adding incremental treatment-signal
monitoring for the 133 cases already in legal/cases/.

Specifically tracks:
  - New cases citing Carpenter v. United States (2018)
  - New cases citing Leaders of a Beautiful Struggle (4th Cir. 2021)
  - New cases citing Chatrie v. United States (2026) -- geofence/ALPR trajectory
  - New cases citing Bartholomew v. Parking Concepts (2026) -- ALPR statutory tort
  - Schmidt v. City of Norfolk (4th Cir. 26-1227) -- status monitoring

Output schema (per record):
  {
    "source": "courtlistener",
    "case_id": str,
    "case_name": str,
    "citation": str,
    "treatment": str,  -- "citing", "distinguished", "overruled", etc.
    "citing_case_id": str,
    "citing_case_name": str,
    "citing_court": str,
    "citing_date": str (ISO 8601 date),
    "relevance_signal": list[str],  -- matched corpus cases
    "scraped_at": str (ISO 8601 UTC)
  }

Usage:
  python scripts/scrapers/courtlistener.py --case-ids 1234567,2345678
  python scripts/scrapers/courtlistener.py --all-corpus
  python scripts/scrapers/courtlistener.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

COURTLISTENER_API_BASE = "https://www.courtlistener.com/api/rest/v4"

PRIORITY_CASES: dict[str, str] = {
    "carpenter-v-united-states": "Carpenter v. United States, 585 U.S. 296 (2018)",
    "leaders-of-a-beautiful-struggle-v-bpd": (
        "Leaders of a Beautiful Struggle v. Baltimore Police Dept., 2 F.4th 330 (4th Cir. 2021)"
    ),
    "chatrie-v-united-states": "Chatrie v. United States, 609 U.S. ___ (2026)",
    "bartholomew-v-parking-concepts": (
        "Bartholomew v. Parking Concepts, Inc., 118 Cal.App.5th 813 (2026)"
    ),
}

MONITORING_CASES: dict[str, str] = {
    "schmidt-v-city-of-norfolk": "Schmidt v. City of Norfolk, 4th Cir. No. 26-1227",
    "in-re-flock-group-alpr": "In re Flock Group Inc. ALPR Litigation, N.D. Cal. 3:26-cv-02375",
}

CORPUS_CASES_DIR = Path("legal/cases")
OUTPUT_ROOT = Path("data/scraped/courtlistener")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now_utc() -> str:
    return datetime.now(UTC).isoformat()


def _get_api_token() -> str | None:
    return os.environ.get("COURTLISTENER_API_TOKEN")


def _fetch_json(url: str, token: str | None = None, timeout: int = 30) -> object:
    headers: dict[str, str] = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Token {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_citing_opinions(opinion_id: str, token: str | None) -> list[dict]:
    url = (
        f"{COURTLISTENER_API_BASE}/citations/"
        f"?citing_opinion={opinion_id}&format=json"
    )
    try:
        data = _fetch_json(url, token)
        if isinstance(data, dict):
            return data.get("results", [])
        return []
    except urllib.error.HTTPError:
        return []


def _load_corpus_case_ids() -> list[str]:
    if not CORPUS_CASES_DIR.exists():
        return []
    ids: list[str] = []
    for case_file in CORPUS_CASES_DIR.glob("*.json"):
        try:
            with open(case_file, encoding="utf-8") as fh:
                case_data = json.load(fh)
            if isinstance(case_data, dict):
                cl_id = case_data.get("courtlistener_id") or case_data.get("id")
                if cl_id:
                    ids.append(str(cl_id))
        except Exception:
            pass
    return ids


def _normalize_treatment(citation: dict, source_case_name: str) -> dict:
    citing_opinion = citation.get("citing_opinion") or {}
    citing_cluster = citation.get("citing_cluster") or {}
    return {
        "source": "courtlistener",
        "case_id": str(citation.get("cited_opinion") or ""),
        "case_name": source_case_name,
        "citation": citation.get("citation_text") or "",
        "treatment": citation.get("treatment") or "citing",
        "citing_case_id": str(
            citing_opinion.get("id") or citing_cluster.get("id") or ""
        ),
        "citing_case_name": (
            citing_cluster.get("case_name") or citing_opinion.get("case_name") or ""
        ),
        "citing_court": citation.get("citing_court") or "",
        "citing_date": ((citing_cluster.get("date_filed") or "")[:10]),
        "relevance_signal": [],
        "scraped_at": _now_utc(),
    }


def _scrape_case(
    case_id: str,
    case_name: str,
    token: str | None,
    out_dir: Path,
    dry_run: bool,
) -> int:
    citations = _fetch_citing_opinions(case_id, token)
    if not citations:
        return 0

    records = [_normalize_treatment(c, case_name) for c in citations]

    if dry_run:
        print(f"  [dry-run] {case_name}: {len(records)} citing opinions")
        return len(records)

    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"{case_id}_{stamp}.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)

    return len(records)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CourtListener treatment signals scraper")
    p.add_argument("--case-ids", help="Comma-separated CourtListener opinion IDs")
    p.add_argument(
        "--all-corpus",
        action="store_true",
        help="Scrape treatment signals for all cases in legal/cases/",
    )
    p.add_argument(
        "--priority-only",
        action="store_true",
        help="Scrape only the priority cases (Carpenter, Chatrie, Bartholomew, etc.)",
    )
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    token = _get_api_token()
    if not token:
        print(
            "Warning: COURTLISTENER_API_TOKEN not set -- rate-limited to anonymous tier",
            file=sys.stderr,
        )

    if args.case_ids:
        case_id_list = [(cid.strip(), cid.strip()) for cid in args.case_ids.split(",")]
    elif args.priority_only:
        case_id_list = list(PRIORITY_CASES.items()) + list(MONITORING_CASES.items())
    elif args.all_corpus:
        corpus_ids = _load_corpus_case_ids()
        case_id_list = [(cid, cid) for cid in corpus_ids]
    else:
        case_id_list = list(PRIORITY_CASES.items()) + list(MONITORING_CASES.items())

    total = 0
    for case_id, case_name in case_id_list:
        out_dir = OUTPUT_ROOT
        try:
            n = _scrape_case(case_id, case_name, token, out_dir, args.dry_run)
            if n:
                print(f"  {case_name}: {n} citing opinions")
                total += n
        except Exception as exc:
            print(f"  error {case_name}: {exc}", file=sys.stderr)

    print(f"\nTotal records: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
