"""Counter-archive writer (v3.9.3).

Every document that passes through the ingest pipeline is preserved in a
human-navigable local archive tree so that every evidence artifact, its
extracted metadata, and all findings can be reviewed and cross-referenced
independently of the SQLite database.

Archive layout:
    data/archive/{jurisdiction}/{YYYY-MM-DD}/{sha256[:12]}/
        original.{ext}      -- raw file bytes, bit-for-bit copy of what was ingested
        manifest.json       -- chain-of-custody record
        findings.json       -- complete findings dict from the analysis pass

manifest.json fields:
    sha256          -- SHA-256 of original bytes
    ingest_at       -- ISO-8601 UTC timestamp
    jurisdiction    -- jurisdiction_id passed to the pipeline
    matter_id       -- portal-native matter identifier (Legistar file number,
                       PrimeGov matter ID, Questys File.ashx ID, etc.)
    portal_url      -- canonical public URL this document was fetched from
    corpus_path     -- human-navigable relative path {jurisdiction}/{date}/{filename}
    source_filename -- original filename as reported by the portal
    file_size_bytes -- byte length of the original file
    audit_pass      -- which pass of analysis produced this archive entry
    engine_version  -- ODIA_VERSION env var at ingest time

The archive is append-only. Each re-analysis (audit pass N+1) writes a new
audit_pass-N+1 subdirectory suffix rather than overwriting the original, so
the delta between passes is preserved.

Usage:
    from oraculus_di_auditor.ingestion.archive import write_archive_entry

    write_archive_entry(
        file_bytes=raw_pdf_bytes,
        filename="AGENDA 14 MAR 2006.pdf",
        jurisdiction="tcpd",
        sha256="abc123...",
        findings={"anomalies": [...]},
        matter_id="164293",
        portal_url="https://publicdocs.co.tulare.ca.us/questys.cmx.webclient/File.ashx?id=164293",
        corpus_path="tcpd/2026-12-15/AGENDA_14_MAR_2006.pdf",
        audit_pass=1,
    )
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Root of the archive tree, relative to the repository root.
# Scripts may override via ODIA_ARCHIVE_DIR env var.
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_DEFAULT_ARCHIVE_ROOT = _REPO_ROOT / "data" / "archive"


def _archive_root() -> Path:
    env = os.environ.get("ODIA_ARCHIVE_DIR", "")
    return Path(env) if env else _DEFAULT_ARCHIVE_ROOT


def _safe_filename(name: str) -> str:
    """Strip characters that are illegal on Windows/Linux filesystems."""
    return re.sub(r'[\\/:*?"<>|]', "_", name)


def write_archive_entry(
    *,
    file_bytes: bytes,
    filename: str,
    jurisdiction: str | None,
    sha256: str,
    findings: dict[str, Any],
    matter_id: str | None = None,
    portal_url: str | None = None,
    corpus_path: str | None = None,
    audit_pass: int = 1,
) -> Path | None:
    """Write a counter-archive entry for one ingested document.

    Returns the archive directory Path on success, None on failure.
    Never raises -- the archive is advisory; a write failure must not
    block the ingest pipeline.
    """
    try:
        root = _archive_root()
        juris = jurisdiction or "unknown"
        date_str = datetime.now(UTC).strftime("%Y-%m-%d")
        sha_prefix = sha256[:12]

        # Pass suffix: first pass has no suffix; subsequent passes are -pass2, -pass3...
        pass_suffix = "" if audit_pass <= 1 else f"-pass{audit_pass}"
        entry_dir = root / juris / date_str / f"{sha_prefix}{pass_suffix}"
        entry_dir.mkdir(parents=True, exist_ok=True)

        # Original file bytes
        ext = Path(filename).suffix or ".bin"
        original_path = entry_dir / f"original{ext}"
        original_path.write_bytes(file_bytes)

        # Chain-of-custody manifest
        manifest = {
            "sha256": sha256,
            "ingest_at": datetime.now(UTC).isoformat(),
            "jurisdiction": juris,
            "matter_id": matter_id,
            "portal_url": portal_url,
            "corpus_path": corpus_path,
            "source_filename": filename,
            "file_size_bytes": len(file_bytes),
            "audit_pass": audit_pass,
            "engine_version": os.environ.get("ODIA_VERSION", "3.9.3"),
        }
        (entry_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Findings
        (entry_dir / "findings.json").write_text(
            json.dumps(findings, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        logger.debug("archive entry written: %s", entry_dir)
        return entry_dir

    except Exception as exc:  # noqa: BLE001
        logger.warning("archive write failed for sha256=%s: %s", sha256[:12], exc)
        return None
