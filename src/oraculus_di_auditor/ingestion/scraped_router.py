"""Scraped source ingestion router.

Normalizes documents produced by the scrapers in scripts/scrapers/ into the
DocContext format used by the ODIA ingestion pipeline, then routes them to
the appropriate detector families.

Supported source types:
  - flock_msa        -- Flock Safety MSA section-level records
  - axon_osp7        -- Axon OSP7 agreement section-level records
  - legistar_agenda  -- Legistar/municipal agenda items
  - ceqanet          -- CEQAnet NOE filings
  - courtlistener    -- CourtListener treatment signal records

Output:
  Normalized DocContext dicts suitable for passing to any odia_legal detector
  or the main analysis pipeline.

DocContext shape (output of normalize()):
  {
    "id": str,                 -- stable hash-based identifier
    "source": str,             -- scraper source name
    "jurisdiction": str,
    "text": str,               -- primary text for detector consumption
    "metadata": dict,          -- source-specific structured fields
    "scraped_at": str,
    "ingest_version": str
  }

Usage (as a library):
  from oraculus_di_auditor.ingestion.scraped_router import ScrapedRouter

  router = ScrapedRouter()
  docs = router.load_directory("data/scraped/legistar_agenda/visalia")
  for doc in docs:
      findings = detect_l27(doc)

Usage (CLI):
  python -m oraculus_di_auditor.ingestion.scraped_router \\
      --source legistar_agenda --jurisdiction visalia
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

INGEST_VERSION = "1.0.0"

_SOURCE_TEXT_FIELDS: dict[str, list[str]] = {
    "flock_msa": ["section_text"],
    "axon_osp7": ["section_text"],
    "legistar_agenda": ["item_title", "item_body", "item_type"],
    "ceqanet": ["project_title", "project_description"],
    "courtlistener": ["case_name", "citing_case_name", "citation"],
}

_DEFAULT_TEXT_FIELDS = ["text", "content", "body", "raw_text"]


# ---------------------------------------------------------------------------
# Core normalization
# ---------------------------------------------------------------------------


def _build_text(record: dict[str, Any], source: str) -> str:
    fields = _SOURCE_TEXT_FIELDS.get(source, _DEFAULT_TEXT_FIELDS)
    parts: list[str] = []
    for field in fields:
        val = record.get(field)
        if isinstance(val, str) and val.strip():
            parts.append(val.strip())
    return "\n\n".join(parts)


def _stable_id(record: dict[str, Any], source: str) -> str:
    key_parts = [
        source,
        record.get("jurisdiction", ""),
        record.get("doc_id") or record.get("filing_id") or record.get("item_id") or "",
        record.get("section") or record.get("meeting_date") or "",
        record.get("scraped_at", ""),
    ]
    raw = "|".join(str(p) for p in key_parts)
    return "scraped:" + hashlib.sha256(raw.encode()).hexdigest()[:16]


def normalize(record: dict[str, Any]) -> dict[str, Any]:
    """Normalize a single scraped record into a DocContext dict.

    Args:
        record: Raw record dict from a scraper output file.

    Returns:
        DocContext dict with 'text' key populated for detector consumption.
    """
    source = record.get("source", "unknown")
    text = _build_text(record, source)
    metadata = {k: v for k, v in record.items() if k not in {"source", "text"}}

    return {
        "id": _stable_id(record, source),
        "source": source,
        "jurisdiction": record.get("jurisdiction", ""),
        "text": text,
        "metadata": metadata,
        "scraped_at": record.get("scraped_at", ""),
        "ingest_version": INGEST_VERSION,
    }


# ---------------------------------------------------------------------------
# Directory loader
# ---------------------------------------------------------------------------


class ScrapedRouter:
    """Load and normalize scraped records from a directory tree."""

    def load_file(self, path: Path) -> list[dict[str, Any]]:
        """Load and normalize all records from a single JSON file."""
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)

        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            return []

        return [normalize(r) for r in data if isinstance(r, dict)]

    def load_directory(self, directory: str | Path) -> list[dict[str, Any]]:
        """Recursively load and normalize all JSON files in a directory."""
        root = Path(directory)
        if not root.exists():
            return []

        docs: list[dict[str, Any]] = []
        for json_file in root.rglob("*.json"):
            try:
                docs.extend(self.load_file(json_file))
            except Exception:
                pass
        return docs

    def route(
        self,
        source: str,
        jurisdiction: str | None = None,
        data_root: str | Path = "data/scraped",
    ) -> list[dict[str, Any]]:
        """Load all normalized docs for a given source and optional jurisdiction."""
        base = Path(data_root) / source
        if jurisdiction:
            base = base / jurisdiction
        return self.load_directory(base)

    def route_all(
        self,
        data_root: str | Path = "data/scraped",
    ) -> list[dict[str, Any]]:
        """Load normalized docs from all source directories."""
        base = Path(data_root)
        if not base.exists():
            return []

        docs: list[dict[str, Any]] = []
        for source_dir in base.iterdir():
            if source_dir.is_dir():
                docs.extend(self.load_directory(source_dir))
        return docs


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _main(argv: list[str] | None = None) -> int:
    import argparse

    p = argparse.ArgumentParser(
        description="Normalize scraped records to DocContext format"
    )
    p.add_argument("--source", help="Source name (e.g. legistar_agenda)")
    p.add_argument("--jurisdiction", help="Jurisdiction slug filter")
    p.add_argument(
        "--data-root",
        default="data/scraped",
        help="Root directory for scraped data (default: data/scraped)",
    )
    p.add_argument("--out", help="Output JSON file path (default: stdout)")
    args = p.parse_args(argv)

    router = ScrapedRouter()

    if args.source:
        docs = router.route(args.source, args.jurisdiction, args.data_root)
    else:
        docs = router.route_all(args.data_root)

    output = json.dumps(docs, ensure_ascii=False, indent=2)

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(output)
        print(f"Wrote {len(docs)} documents to {args.out}")
    else:
        print(output)

    return 0


if __name__ == "__main__":
    sys.exit(_main())
