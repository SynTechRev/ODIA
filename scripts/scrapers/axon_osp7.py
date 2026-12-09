"""Axon OSP7 agreement section-level scraper.

Pulls section-level text from Axon Officer Safety Plan 7 (OSP7) agreements across
all jurisdictions in the ODIA corpus.  Outputs one JSON record per OSP7 section
to data/scraped/axon_osp7/{jurisdiction}/.

OSP7 is Axon's bundled officer-safety package that includes body-worn cameras,
TASER 10, digital evidence management (Evidence.com), Draft One (AI report-writing
under PC 13663), and ALPR add-ons.  Detecting section-level text from OSP7 supports
both the PC 13663 (AI report-writing) and Civil Code 1798.90.51/1798.90.54 (ALPR)
detector families.

Output schema (per record):
  {
    "source": "axon_osp7",
    "jurisdiction": str,
    "doc_id": str,
    "filename": str,
    "section": str,
    "section_text": str,
    "contains_draft_one": bool,
    "contains_alpr": bool,
    "scraped_at": str (ISO 8601 UTC)
  }

Usage:
  python scripts/scrapers/axon_osp7.py --jurisdiction tcso
  python scripts/scrapers/axon_osp7.py --all
  python scripts/scrapers/axon_osp7.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    fitz = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_SECTION_HEADER_RE = re.compile(
    r"^(?:(?:\d+\.)+\s+[A-Z]|[A-Z]{2,}\s+[A-Z]|ARTICLE\s+[IVXLCDM]+|"
    r"Section\s+\d+[\.\:]?)",
    re.MULTILINE,
)

_AXON_SIGNATURE_RE = re.compile(
    r"\b(?:Axon\s+Enterprise|AXON\s+ENTERPRISE|Axon\s+OSP|Officer\s+Safety\s+Plan)\b",
    re.IGNORECASE,
)

_OSP7_SIGNATURE_RE = re.compile(
    r"\b(?:OSP\s*7|Officer\s+Safety\s+Plan\s+7|OSP7|Officer\s+Safety\s+Package\s+7)\b",
    re.IGNORECASE,
)

_DRAFT_ONE_RE = re.compile(
    r"\b(?:Draft\s+One|DraftOne|AI\s+(?:report.?writing|narrative\s+draft)|"
    r"automated\s+(?:report|narrative)\s+(?:draft|writing)|"
    r"report.?writing\s+AI|AI.?generated\s+(?:report|narrative))\b",
    re.IGNORECASE,
)

_ALPR_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+reader|license\s+plate\s+reader|LPR)\b",
    re.IGNORECASE,
)

OUTPUT_ROOT = Path("data/scraped/axon_osp7")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now_utc() -> str:
    return datetime.now(UTC).isoformat()


def _extract_sections(text: str) -> list[tuple[str, str]]:
    matches = list(_SECTION_HEADER_RE.finditer(text))
    if not matches:
        return [("full_text", text)]

    sections: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        header = m.group(0).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if body:
            sections.append((header, body))
    return sections


def _is_axon_osp7(text: str) -> bool:
    return bool(_AXON_SIGNATURE_RE.search(text)) and bool(
        _OSP7_SIGNATURE_RE.search(text)
    )


def _extract_text_from_pdf(pdf_path: Path) -> str:
    if fitz is None:
        raise ImportError("pymupdf is required: pip install pymupdf")
    parts: list[str] = []
    with fitz.open(str(pdf_path)) as doc:
        for page in doc:
            parts.append(page.get_text())
    return "\n".join(parts)


def _scrape_file(
    pdf_path: Path,
    jurisdiction: str,
    out_dir: Path,
    dry_run: bool,
) -> int:
    full_text = _extract_text_from_pdf(pdf_path)
    if not _is_axon_osp7(full_text):
        return 0

    sections = _extract_sections(full_text)
    records: list[dict] = []
    scraped_at = _now_utc()
    for section_header, section_body in sections:
        records.append(
            {
                "source": "axon_osp7",
                "jurisdiction": jurisdiction,
                "doc_id": pdf_path.stem,
                "filename": pdf_path.name,
                "section": section_header,
                "section_text": section_body,
                "contains_draft_one": bool(_DRAFT_ONE_RE.search(section_body)),
                "contains_alpr": bool(_ALPR_RE.search(section_body)),
                "scraped_at": scraped_at,
            }
        )

    if dry_run:
        print(f"  [dry-run] {pdf_path.name}: {len(records)} sections")
        return len(records)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{pdf_path.stem}.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)

    return len(records)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Axon OSP7 agreement section-level scraper")
    p.add_argument("--jurisdiction", help="Single jurisdiction slug to scrape")
    p.add_argument(
        "--all", action="store_true", help="Scrape all configured jurisdictions"
    )
    p.add_argument("--corpus-root", default="data/raw", help="Root corpus directory")
    p.add_argument(
        "--dry-run", action="store_true", help="Report without writing output"
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    corpus_root = Path(args.corpus_root)

    if args.all:
        jurisdictions = [d.name for d in corpus_root.iterdir() if d.is_dir()]
    elif args.jurisdiction:
        jurisdictions = [args.jurisdiction]
    else:
        print("Error: specify --jurisdiction <slug> or --all", file=sys.stderr)
        return 1

    total = 0
    for jur in sorted(jurisdictions):
        jur_dir = corpus_root / jur
        if not jur_dir.is_dir():
            continue
        out_dir = OUTPUT_ROOT / jur
        for pdf_path in jur_dir.rglob("*.pdf"):
            try:
                n = _scrape_file(pdf_path, jur, out_dir, args.dry_run)
                if n:
                    print(f"  {jur}/{pdf_path.name}: {n} sections")
                    total += n
            except Exception as exc:
                print(f"  error {pdf_path.name}: {exc}", file=sys.stderr)

    print(f"\nTotal records: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
