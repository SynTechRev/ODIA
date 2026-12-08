"""Legistar/municipal agenda archive scraper.

Fetches agenda items from Legistar-powered municipal council portals (and compatible
agenda systems) for each configured jurisdiction.  Runs weekly.  Outputs one JSON
record per agenda item to data/scraped/legistar_agenda/{jurisdiction}/.

Supports the L-27 Consent Calendar Burial detector (Alert #451 substrate).

Legistar API v2 endpoints used:
  GET /v1/{client}/Meetings
  GET /v1/{client}/Matters
  GET /v1/{client}/MeetingItems

Jurisdictions not on Legistar fall back to direct PDF agenda fetch from the
configured agenda_url in jurisdiction config.

Output schema (per record):
  {
    "source": "legistar_agenda",
    "jurisdiction": str,
    "meeting_id": str | int,
    "meeting_date": str (ISO 8601 date),
    "item_id": str | int,
    "item_type": str,       -- e.g. "Consent Calendar", "Action Item"
    "item_title": str,
    "item_body": str,
    "attachments": list[{"name": str, "url": str}],
    "consent_calendar": bool,
    "surveillance_signal": bool,
    "scraped_at": str (ISO 8601 UTC)
  }

Usage:
  python scripts/scrapers/legistar_agenda.py --jurisdiction visalia
  python scripts/scrapers/legistar_agenda.py --all --since 2026-01-01
  python scripts/scrapers/legistar_agenda.py --dry-run --jurisdiction fresno
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LEGISTAR_API_BASE = "https://webapi.legistar.com/v1"

_CONSENT_CALENDAR_RE = re.compile(
    r"\b(?:consent\s+calendar|consent\s+agenda|consent\s+item|"
    r"routine\s+calendar|omnibus\s+motion|block\s+vote)\b",
    re.IGNORECASE,
)

_SURVEILLANCE_SIGNAL_RE = re.compile(
    r"\b(?:ALPR|license\s+plate\s+reader|body.worn\s+camera|BWC|"
    r"facial\s+recognition|drone|UAV|UAS|shot\s+spotter|"
    r"Flock\s+Safety|Flock\s+Group|Axon|surveillance\s+technology|"
    r"AB\s*481|predictive\s+policing|real.time\s+crime\s+center)\b",
    re.IGNORECASE,
)

OUTPUT_ROOT = Path("data/scraped/legistar_agenda")

LEGISTAR_CLIENTS: dict[str, str] = {
    "visalia": "visalia",
    "fresno": "fresno",
    "tulare-county": "tularecounty",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now_utc() -> str:
    return datetime.now(UTC).isoformat()


def _fetch_json(url: str, timeout: int = 30) -> object:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_meetings(client: str, since: date | None) -> list[dict]:
    url = f"{LEGISTAR_API_BASE}/{client}/Meetings"
    if since:
        url += f"?$filter=MeetingDate+ge+datetime'{since.isoformat()}'"
    data = _fetch_json(url)
    return data if isinstance(data, list) else []


def _fetch_items(client: str, meeting_id: int) -> list[dict]:
    url = f"{LEGISTAR_API_BASE}/{client}/MeetingItems/{meeting_id}"
    try:
        data = _fetch_json(url)
        return data if isinstance(data, list) else []
    except urllib.error.HTTPError:
        return []


def _normalize_item(
    jurisdiction: str,
    meeting: dict,
    item: dict,
) -> dict:
    title = item.get("MatterTitle") or item.get("Title") or ""
    body = item.get("MatterBodyText") or item.get("Text") or ""
    item_type = item.get("EventItemAgendaNumber") or item.get("MatterTypeName") or ""
    combined = f"{title} {body} {item_type}"

    attachments: list[dict] = []
    for att in item.get("EventItemMatterAttachments") or []:
        attachments.append(
            {
                "name": att.get("MatterAttachmentName") or att.get("Name") or "",
                "url": att.get("MatterAttachmentHyperlink")
                or att.get("Hyperlink")
                or "",
            }
        )

    return {
        "source": "legistar_agenda",
        "jurisdiction": jurisdiction,
        "meeting_id": meeting.get("MeetingId") or meeting.get("EventId"),
        "meeting_date": (meeting.get("MeetingDate") or "")[:10],
        "item_id": item.get("EventItemId") or item.get("MatterItemId"),
        "item_type": item_type,
        "item_title": title,
        "item_body": body,
        "attachments": attachments,
        "consent_calendar": bool(_CONSENT_CALENDAR_RE.search(combined)),
        "surveillance_signal": bool(_SURVEILLANCE_SIGNAL_RE.search(combined)),
        "scraped_at": _now_utc(),
    }


def _scrape_jurisdiction(
    jurisdiction: str,
    since: date | None,
    out_dir: Path,
    dry_run: bool,
) -> int:
    client = LEGISTAR_CLIENTS.get(jurisdiction)
    if not client:
        print(f"  skip {jurisdiction}: no Legistar client configured", file=sys.stderr)
        return 0

    meetings = _fetch_meetings(client, since)
    records: list[dict] = []
    for meeting in meetings:
        mid = meeting.get("MeetingId") or meeting.get("EventId")
        if not mid:
            continue
        items = _fetch_items(client, int(mid))
        for item in items:
            records.append(_normalize_item(jurisdiction, meeting, item))

    if not records:
        return 0

    if dry_run:
        consent_count = sum(1 for r in records if r["consent_calendar"])
        surveillance_count = sum(1 for r in records if r["surveillance_signal"])
        print(
            f"  [dry-run] {jurisdiction}: {len(records)} items "
            f"({consent_count} consent, {surveillance_count} surveillance signal)"
        )
        return len(records)

    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"meetings_{stamp}.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)

    return len(records)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Legistar/municipal agenda archive scraper")
    p.add_argument("--jurisdiction", help="Single jurisdiction slug")
    p.add_argument(
        "--all", action="store_true", help="Scrape all configured jurisdictions"
    )
    p.add_argument(
        "--since",
        help="Fetch meetings on or after this date (YYYY-MM-DD)",
        default=None,
    )
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)

    since: date | None = None
    if args.since:
        since = date.fromisoformat(args.since)

    if args.all:
        jurisdictions = list(LEGISTAR_CLIENTS.keys())
    elif args.jurisdiction:
        jurisdictions = [args.jurisdiction]
    else:
        print("Error: specify --jurisdiction <slug> or --all", file=sys.stderr)
        return 1

    total = 0
    for jur in sorted(jurisdictions):
        out_dir = OUTPUT_ROOT / jur
        try:
            n = _scrape_jurisdiction(jur, since, out_dir, args.dry_run)
            if n:
                print(f"  {jur}: {n} items")
                total += n
        except Exception as exc:
            print(f"  error {jur}: {exc}", file=sys.stderr)

    print(f"\nTotal items: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
