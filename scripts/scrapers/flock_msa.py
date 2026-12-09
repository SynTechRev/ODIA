"""Flock Safety MSA section-level scraper.

Pulls section-level text from Flock Safety Master Service Agreements across
all jurisdictions in the ODIA corpus.  Outputs one JSON record per MSA section
to data/scraped/flock_msa/{jurisdiction}/.

Input sources:
  - Local PDF corpus (data/raw/ or configured corpus path)
  - Filtering: documents matching Flock Safety vendor signature

Output schema (per record):
  {
    "source": "flock_msa",
    "jurisdiction": str,
    "doc_id": str,
    "filename": str,
    "section": str,
    "section_text": str,
    "page": int,
    "scraped_at": str (ISO 8601 UTC)
  }

Usage:
  python scripts/scrapers/flock_msa.py --jurisdiction visalia-pd
  python scripts/scrapers/flock_msa.py --all
  python scripts/scrapers/flock_msa.py --dry-run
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

_FLOCK_SIGNATURE_RE = re.compile(
    r"\b(?:Flock\s+Safety|Flock\s+Group|FLOCK\s+SAFETY)\b",
    re.IGNORECASE,
)

_MSA_SIGNATURE_RE = re.compile(
    r"\b(?:Master\s+Service\s+Agreement|MSA|Service\s+Agreement|"
    r"Law\s+Enforcement\s+(?:Service|Agreement)|ALPR\s+(?:Service|Agreement))\b",
    re.IGNORECASE,
)

OUTPUT_ROOT = Path("data/scraped/flock_msa")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now_utc() -> str:
    return datetime.now(UTC).isoformat()


def _extract_sections(text: str) -> list[tuple[str, str]]:
    """Split text into (section_header, section_body) pairs."""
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


def _is_flock_msa(text: str) -> bool:
    return bool(_FLOCK_SIGNATURE_RE.search(text)) and bool(
        _MSA_SIGNATURE_RE.search(text)
    )


def _extract_text_from_pdf(pdf_path: Path) -> tuple[str, list[tuple[int, str]]]:
    """Return (full_text, [(page_num, page_text), ...])."""
    if fitz is None:
        raise ImportError("pymupdf is required: pip install pymupdf")
    pages: list[tuple[int, str]] = []
    full_text_parts: list[str] = []
    with fitz.open(str(pdf_path)) as doc:
        for i, page in enumerate(doc):
            page_text = page.get_text()
            pages.append((i + 1, page_text))
            full_text_parts.append(page_text)
    return "\n".join(full_text_parts), pages


def _scrape_file(
    pdf_path: Path,
    jurisdiction: str,
    out_dir: Path,
    dry_run: bool,
) -> int:
    """Scrape one PDF file. Returns number of records written."""
    full_text, pages = _extract_text_from_pdf(pdf_path)
    if not _is_flock_msa(full_text):
        return 0

    sections = _extract_sections(full_text)
    records: list[dict] = []
    for section_header, section_body in sections:
        records.append(
            {
                "source": "flock_msa",
                "jurisdiction": jurisdiction,
                "doc_id": pdf_path.stem,
                "filename": pdf_path.name,
                "section": section_header,
                "section_text": section_body,
                "page": None,
                "scraped_at": _now_utc(),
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
    p = argparse.ArgumentParser(description="Flock Safety MSA section-level scraper")
    p.add_argument("--jurisdiction", help="Single jurisdiction slug to scrape")
    p.add_argument(
        "--all", action="store_true", help="Scrape all configured jurisdictions"
    )
    p.add_argument(
        "--corpus-root",
        default="data/raw",
        help="Root directory containing jurisdiction subdirectories (default: data/raw)",
    )
    p.add_argument(
        "--dry-run", action="store_true", help="Report without writing output files"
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

    total_records = 0
    for jur in sorted(jurisdictions):
        jur_dir = corpus_root / jur
        if not jur_dir.is_dir():
            print(f"  skip {jur}: directory not found", file=sys.stderr)
            continue
        out_dir = OUTPUT_ROOT / jur
        for pdf_path in jur_dir.rglob("*.pdf"):
            try:
                n = _scrape_file(pdf_path, jur, out_dir, args.dry_run)
                if n:
                    print(f"  {jur}/{pdf_path.name}: {n} sections")
                    total_records += n
            except Exception as exc:
                print(f"  error {pdf_path.name}: {exc}", file=sys.stderr)

    print(f"\nTotal records: {total_records}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
