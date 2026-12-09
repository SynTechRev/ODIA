"""CEQAnet portal NOE filing scraper.

Fetches Notice of Exemption (NOE) filings from the California CEQAnet portal
(ceqanet.opr.ca.gov) for configured jurisdictions.  Runs weekly.

NOE filings are relevant to the ODIA corpus because surveillance infrastructure
(camera towers, ALPR networks, data center construction) is frequently exempt
from CEQA environmental review via categorical exemptions, and the absence of
adequate CEQA analysis for surveillance deployments is a governance gap signal.

Output schema (per record):
  {
    "source": "ceqanet",
    "jurisdiction": str,
    "filing_id": str,
    "project_title": str,
    "project_description": str,
    "lead_agency": str,
    "filing_date": str (ISO 8601 date),
    "exemption_type": str,
    "exemption_class": str,
    "surveillance_signal": bool,
    "raw_url": str,
    "scraped_at": str (ISO 8601 UTC)
  }

Usage:
  python scripts/scrapers/ceqanet.py --county Tulare
  python scripts/scrapers/ceqanet.py --county Fresno --since 2026-01-01
  python scripts/scrapers/ceqanet.py --dry-run --county Tulare
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CEQANET_SEARCH_URL = "https://ceqanet.opr.ca.gov/Search/SearchResults"

_SURVEILLANCE_SIGNAL_RE = re.compile(
    r"\b(?:ALPR|license\s+plate\s+reader|body.worn\s+camera|BWC|"
    r"surveillance\s+(?:camera|system|tower|network)|"
    r"facial\s+recognition|drone|UAV|UAS|data\s+center|"
    r"real.time\s+crime\s+center|Flock|Axon|Motorola\s+Solutions|"
    r"communications\s+tower|cell\s+tower|DAS\s+system)\b",
    re.IGNORECASE,
)

_NOE_FILING_RE = re.compile(
    r"\b(?:Notice\s+of\s+Exemption|NOE|Categorical\s+Exemption|"
    r"Statutory\s+Exemption|CEQA\s+Exemption)\b",
    re.IGNORECASE,
)

OUTPUT_ROOT = Path("data/scraped/ceqanet")

COUNTY_TO_JURISDICTION: dict[str, str] = {
    "Tulare": "tulare-county",
    "Fresno": "fresnocounty",
    "Kings": "kings-county",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now_utc() -> str:
    return datetime.now(UTC).isoformat()


def _fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ODIA-ceqanet-scraper/1.0",
            "Accept": "text/html,application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _parse_noe_records_from_html(
    html: str, county: str, jurisdiction: str
) -> list[dict]:
    scraped_at = _now_utc()
    records: list[dict] = []

    row_pattern = re.compile(
        r"<tr[^>]*>.*?</tr>",
        re.DOTALL | re.IGNORECASE,
    )
    td_pattern = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
    link_pattern = re.compile(r'href=["\']([^"\']+ceqanet[^"\']*)["\']', re.IGNORECASE)

    for row_match in row_pattern.finditer(html):
        row_html = row_match.group(0)
        tds = td_pattern.findall(row_html)
        if len(tds) < 4:
            continue

        def _strip(s: str) -> str:
            return re.sub(r"<[^>]+>", "", s).strip()

        filing_id = _strip(tds[0]) if tds else ""
        project_title = _strip(tds[1]) if len(tds) > 1 else ""
        lead_agency = _strip(tds[2]) if len(tds) > 2 else ""
        filing_date = _strip(tds[3]) if len(tds) > 3 else ""
        project_description = _strip(tds[4]) if len(tds) > 4 else ""

        raw_url = ""
        link_m = link_pattern.search(row_html)
        if link_m:
            raw_url = link_m.group(1)

        combined = f"{project_title} {project_description} {lead_agency}"
        if not _NOE_FILING_RE.search(combined) and not filing_id:
            continue

        records.append(
            {
                "source": "ceqanet",
                "jurisdiction": jurisdiction,
                "filing_id": filing_id,
                "project_title": project_title,
                "project_description": project_description,
                "lead_agency": lead_agency,
                "filing_date": filing_date,
                "exemption_type": "Notice of Exemption",
                "exemption_class": "",
                "surveillance_signal": bool(_SURVEILLANCE_SIGNAL_RE.search(combined)),
                "raw_url": raw_url,
                "scraped_at": scraped_at,
            }
        )

    return records


def _scrape_county(
    county: str,
    since: date | None,
    out_dir: Path,
    dry_run: bool,
) -> int:
    jurisdiction = COUNTY_TO_JURISDICTION.get(county, county.lower().replace(" ", "-"))

    params: dict[str, str] = {
        "County": county,
        "DocType": "NOE",
    }
    if since:
        params["StartDate"] = since.isoformat()

    url = CEQANET_SEARCH_URL + "?" + urllib.parse.urlencode(params)
    html = _fetch_text(url)
    records = _parse_noe_records_from_html(html, county, jurisdiction)

    if not records:
        return 0

    if dry_run:
        surveillance_count = sum(1 for r in records if r["surveillance_signal"])
        print(
            f"  [dry-run] {county}: {len(records)} NOE filings "
            f"({surveillance_count} surveillance signal)"
        )
        return len(records)

    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"noe_{stamp}.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)

    return len(records)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CEQAnet NOE filing scraper")
    p.add_argument("--county", help="California county name (e.g. Tulare, Fresno)")
    p.add_argument("--all", action="store_true", help="Scrape all configured counties")
    p.add_argument("--since", help="Fetch filings on or after this date (YYYY-MM-DD)")
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)

    since: date | None = None
    if args.since:
        since = date.fromisoformat(args.since)

    if args.all:
        counties = list(COUNTY_TO_JURISDICTION.keys())
    elif args.county:
        counties = [args.county]
    else:
        print("Error: specify --county <name> or --all", file=sys.stderr)
        return 1

    total = 0
    for county in sorted(counties):
        out_dir = OUTPUT_ROOT / county.lower()
        try:
            n = _scrape_county(county, since, out_dir, args.dry_run)
            if n:
                print(f"  {county}: {n} NOE filings")
                total += n
        except Exception as exc:
            print(f"  error {county}: {exc}", file=sys.stderr)

    print(f"\nTotal records: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
