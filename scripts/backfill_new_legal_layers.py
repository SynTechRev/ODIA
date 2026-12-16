"""Backfill L-11, L-12, L-13, L-27, L-28 findings for existing corpus documents.

Runs only the five detectors that were added to the pipeline AFTER the bulk
of the corpus was ingested.  Unlike backfill_legal_findings.py this script
does NOT skip documents that already have other legal-layer findings -- it
only skips documents that already have findings on the specific new layers.

Usage:
    python scripts/backfill_new_legal_layers.py --corpus-dir data/retrieved
    python scripts/backfill_new_legal_layers.py --corpus-dir data/archive
    python scripts/backfill_new_legal_layers.py --corpus-dir cache/tcpd_primegov
    python scripts/backfill_new_legal_layers.py --corpus-dir data/retrieved --dry-run
    python scripts/backfill_new_legal_layers.py --corpus-dir data/retrieved --force
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from oraculus_di_auditor.db.models import Analysis, Anomaly, Document  # noqa: E402
from oraculus_di_auditor.db.session import get_db, init_db  # noqa: E402
from oraculus_di_auditor.ingestion.engine import ingest_document  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

NEW_LEGAL_LAYERS: list[str] = [
    "odia_legal.detectors.l11_cpra_refusal_pattern",
    "odia_legal.detectors.l12_litigation_response",
    "odia_legal.detectors.l13_post_admission_non_action",
    "odia_legal.detectors.l27_consent_calendar_burial",
    "odia_legal.detectors.l28_vendor_substitution",
]

NEW_LAYER_IDS = {m.split(".")[-1] for m in NEW_LEGAL_LAYERS}

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".html", ".htm", ".xml", ".docx"}

_CACHE_DIR = REPO_ROOT / ".text_cache"


def _cache_key(path: Path) -> str:
    stat = path.stat()
    raw = f"{path.resolve()}|{stat.st_mtime}|{stat.st_size}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _build_filename_map(db) -> dict[str, str]:
    rows = db.query(Document.document_id, Document.title).all()
    fname_map: dict[str, str] = {}
    for doc_id, title in rows:
        has_prefix = (
            doc_id is not None
            and len(doc_id) < 64
            and "_" in doc_id
            and len(doc_id.split("_", 1)[0]) == 8
        )
        fname = (
            title.split("_", 1)[1] if has_prefix and title and "_" in title else title
        ) or ""
        if fname:
            fname_map.setdefault(fname, doc_id)
            fname_map.setdefault(Path(fname).stem, doc_id)
    return fname_map


def _extract_text(file_path: Path) -> str | None:
    cache_file = _CACHE_DIR / (_cache_key(file_path) + ".txt")
    if cache_file.exists():
        text = cache_file.read_text(encoding="utf-8", errors="replace")
        return text.strip() or None
    try:
        doc = ingest_document(str(file_path))
        return doc.get("text") or doc.get("content") or ""
    except Exception:
        return None


def _has_new_layer_findings(db, analysis_id: int) -> bool:
    return (
        db.query(Anomaly)
        .filter(Anomaly.analysis_id == analysis_id)
        .filter(Anomaly.layer.in_(NEW_LAYER_IDS))
        .first()
        is not None
    )


def _run_new_detectors(text: str) -> list[dict]:
    findings: list[dict] = []
    for mod_path in NEW_LEGAL_LAYERS:
        try:
            mod = importlib.import_module(mod_path)
            findings.extend(mod.detect({"text": text}))
        except Exception as exc:
            logger.debug("detector %s skipped: %s", mod_path.split(".")[-1], exc)
    return findings


def backfill(
    corpus_dir: Path,
    *,
    dry_run: bool = False,
    limit: int | None = None,
    force: bool = False,
) -> dict[str, int]:
    if not corpus_dir.exists():
        logger.error("corpus directory not found: %s", corpus_dir)
        sys.exit(1)

    init_db()

    with get_db() as db:
        fname_map = _build_filename_map(db)

    logger.info("Filename map: %d entries", len(fname_map))

    stats = {
        "files_found": 0,
        "no_db_match": 0,
        "skipped_already_done": 0,
        "no_text": 0,
        "processed": 0,
        "findings_added": 0,
        "errors": 0,
    }

    source_files = sorted(
        f for f in corpus_dir.rglob("*") if f.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    if limit:
        source_files = source_files[:limit]

    stats["files_found"] = len(source_files)
    logger.info("Found %d source files in %s", len(source_files), corpus_dir)
    if dry_run:
        logger.info("DRY RUN -- nothing will be written")

    for i, file_path in enumerate(source_files, 1):
        fname = file_path.name
        doc_id = fname_map.get(fname) or fname_map.get(file_path.stem)
        if doc_id is None:
            stats["no_db_match"] += 1
            continue

        with get_db() as db:
            analysis = (
                db.query(Analysis)
                .filter(Analysis.document_id == doc_id)
                .order_by(Analysis.analysis_timestamp.desc())
                .first()
            )
            if analysis is None:
                stats["no_db_match"] += 1
                continue

            if not force and _has_new_layer_findings(db, analysis.id):
                stats["skipped_already_done"] += 1
                continue

            analysis_id = analysis.id

        text = _extract_text(file_path)
        if not text or not text.strip():
            stats["no_text"] += 1
            continue

        try:
            findings = _run_new_detectors(text)
        except Exception as exc:
            stats["errors"] += 1
            logger.warning("ERROR %s: %s", file_path.name, exc)
            continue

        if not dry_run and findings:
            with get_db() as db:
                for finding in findings:
                    db.add(
                        Anomaly(
                            analysis_id=analysis_id,
                            anomaly_id=finding.get("id", "unknown"),
                            issue=finding.get("issue", ""),
                            severity=finding.get("severity", "low"),
                            layer=finding.get("layer", "unknown"),
                            details_json=json.dumps(finding.get("details", {})),
                        )
                    )
                db.commit()

        stats["processed"] += 1
        stats["findings_added"] += len(findings)

        if i % 500 == 0 or i == len(source_files):
            logger.info(
                "[%d/%d] running total: %d processed, %d findings",
                i,
                len(source_files),
                stats["processed"],
                stats["findings_added"],
            )

    return stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Backfill L-11/L-12/L-13/L-27/L-28 findings from source files"
    )
    parser.add_argument("--corpus-dir", required=True, metavar="DIR")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run even if doc already has these new-layer findings",
    )
    args = parser.parse_args()

    stats = backfill(
        Path(args.corpus_dir),
        dry_run=args.dry_run,
        limit=args.limit,
        force=args.force,
    )

    print()
    print("Backfill complete:")
    print(f"  Source files found  : {stats['files_found']:,}")
    print(f"  No DB match         : {stats['no_db_match']:,}")
    print(f"  Already done (skip) : {stats['skipped_already_done']:,}")
    print(f"  No text extracted   : {stats['no_text']:,}")
    print(f"  Processed           : {stats['processed']:,}")
    print(f"  Findings added      : {stats['findings_added']:,}")
    if stats["errors"]:
        print(f"  Errors              : {stats['errors']:,}")
    if args.dry_run:
        print("  (dry run -- nothing written)")


if __name__ == "__main__":
    main()
