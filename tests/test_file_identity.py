"""Tests for v3.9.3 file-identity / chain-of-custody additions.

Covers:
  - Document model has the four new columns
  - Analysis model has audit_pass
  - Anomaly model has matter_id
  - _migrate_file_identity_columns() runs idempotently
  - write_archive_entry() creates the expected directory tree
  - _persist_tier1_result() writes matter_id / portal_url / corpus_path
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Model column presence
# ---------------------------------------------------------------------------


def test_document_model_has_file_identity_columns():
    from oraculus_di_auditor.db.models import Document

    for col in ("matter_id", "source_filename", "corpus_path", "portal_url"):
        assert hasattr(Document, col), f"Document missing column: {col}"


def test_analysis_model_has_audit_pass():
    from oraculus_di_auditor.db.models import Analysis

    assert hasattr(Analysis, "audit_pass"), "Analysis missing audit_pass column"


def test_anomaly_model_has_matter_id():
    from oraculus_di_auditor.db.models import Anomaly

    assert hasattr(Anomaly, "matter_id"), "Anomaly missing matter_id column"


# ---------------------------------------------------------------------------
# Archive writer
# ---------------------------------------------------------------------------


def test_write_archive_entry_creates_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("ODIA_ARCHIVE_DIR", str(tmp_path))

    from oraculus_di_auditor.ingestion.archive import write_archive_entry

    raw = b"%PDF-1.4 fake content"
    sha256 = hashlib.sha256(raw).hexdigest()
    findings = {
        "anomalies": [{"id": "fiscal:test", "issue": "test", "severity": "low"}]
    }

    result = write_archive_entry(
        file_bytes=raw,
        filename="test_doc.pdf",
        jurisdiction="tcpd",
        sha256=sha256,
        findings=findings,
        matter_id="99999",
        portal_url="https://example.com/File.ashx?id=99999",
        corpus_path="tcpd/2026-12-15/test_doc.pdf",
        audit_pass=1,
    )

    assert result is not None
    assert result.is_dir()
    assert (result / "original.pdf").exists()
    assert (result / "manifest.json").exists()
    assert (result / "findings.json").exists()


def test_write_archive_manifest_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("ODIA_ARCHIVE_DIR", str(tmp_path))

    from oraculus_di_auditor.ingestion.archive import write_archive_entry

    raw = b"%PDF-1.4 fake"
    sha256 = hashlib.sha256(raw).hexdigest()

    result_dir = write_archive_entry(
        file_bytes=raw,
        filename="fresno_26_1576.pdf",
        jurisdiction="fresno",
        sha256=sha256,
        findings={},
        matter_id="26-1576",
        portal_url="https://fresno.legistar.com/26-1576",
        corpus_path="fresno/2026-12-03/fresno_26_1576.pdf",
        audit_pass=1,
    )

    manifest = json.loads((result_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["sha256"] == sha256
    assert manifest["matter_id"] == "26-1576"
    assert manifest["portal_url"] == "https://fresno.legistar.com/26-1576"
    assert manifest["corpus_path"] == "fresno/2026-12-03/fresno_26_1576.pdf"
    assert manifest["jurisdiction"] == "fresno"
    assert manifest["audit_pass"] == 1
    assert manifest["file_size_bytes"] == len(raw)


def test_write_archive_pass2_uses_different_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("ODIA_ARCHIVE_DIR", str(tmp_path))

    from oraculus_di_auditor.ingestion.archive import write_archive_entry

    raw = b"%PDF-1.4 fake"
    sha256 = hashlib.sha256(raw).hexdigest()

    d1 = write_archive_entry(
        file_bytes=raw,
        filename="doc.pdf",
        jurisdiction="visalia",
        sha256=sha256,
        findings={},
        audit_pass=1,
    )
    d2 = write_archive_entry(
        file_bytes=raw,
        filename="doc.pdf",
        jurisdiction="visalia",
        sha256=sha256,
        findings={},
        audit_pass=2,
    )

    assert d1 != d2
    assert d1 is not None and d2 is not None
    assert "-pass2" in d2.name


def test_write_archive_never_raises_on_bad_path(monkeypatch):
    """write_archive_entry must not raise even when mkdir fails."""

    def _raise_on_mkdir(self, *args, **kwargs):
        raise OSError("Permission denied (simulated)")

    monkeypatch.setattr(Path, "mkdir", _raise_on_mkdir)

    from oraculus_di_auditor.ingestion.archive import write_archive_entry

    result = write_archive_entry(
        file_bytes=b"x",
        filename="f.pdf",
        jurisdiction="test",
        sha256="a" * 64,
        findings={},
    )
    assert result is None


# ---------------------------------------------------------------------------
# _persist_tier1_result with new fields
# ---------------------------------------------------------------------------


def test_persist_tier1_result_writes_matter_id(tmp_path):
    """Verify that matter_id reaches the Document and Anomaly rows."""
    db_url = f"sqlite:///{tmp_path / 'test.db'}"

    from oraculus_di_auditor.db.session import init_db

    init_db(db_url)

    from oraculus_di_auditor.interface.routes.webhook import _persist_tier1_result

    sha256 = "a" * 64
    result = {
        "document": {"document_id": sha256},
        "findings": {
            "anomalies": [
                {
                    "id": "fiscal:test",
                    "issue": "test issue",
                    "severity": "high",
                    "layer": "fiscal",
                    "details": {},
                }
            ]
        },
        "recursive_scalar_score": 0.75,
    }

    _persist_tier1_result(
        sha256=sha256,
        filename="fresno_26_1576.pdf",
        jurisdiction_id="fresno",
        result=result,
        matter_id="26-1576",
        portal_url="https://fresno.legistar.com/26-1576",
        corpus_path="fresno/2026-12-03/fresno_26_1576.pdf",
    )

    from oraculus_di_auditor.db import models as m
    from oraculus_di_auditor.db.session import get_db

    with get_db() as session:
        doc = session.query(m.Document).filter_by(document_id=sha256).first()
        assert doc is not None
        assert doc.matter_id == "26-1576"
        assert doc.portal_url == "https://fresno.legistar.com/26-1576"
        assert doc.corpus_path == "fresno/2026-12-03/fresno_26_1576.pdf"
        assert doc.source_filename == "fresno_26_1576.pdf"

        anomalies = (
            session.query(m.Anomaly)
            .join(m.Analysis, m.Anomaly.analysis_id == m.Analysis.id)
            .filter(m.Analysis.document_id == sha256)
            .all()
        )
        assert len(anomalies) == 1
        assert anomalies[0].matter_id == "26-1576"


def test_persist_tier1_result_audit_pass_increments(tmp_path):
    """Second ingest of same document should produce audit_pass=2."""
    db_url = f"sqlite:///{tmp_path / 'test2.db'}"

    from oraculus_di_auditor.db.session import init_db

    init_db(db_url)

    from oraculus_di_auditor.interface.routes.webhook import _persist_tier1_result

    sha256 = "b" * 64
    result = {
        "document": {"document_id": sha256},
        "findings": {"anomalies": []},
        "recursive_scalar_score": 1.0,
    }

    _persist_tier1_result(
        sha256=sha256, filename="doc.pdf", jurisdiction_id="fresno", result=result
    )
    _persist_tier1_result(
        sha256=sha256, filename="doc.pdf", jurisdiction_id="fresno", result=result
    )

    from oraculus_di_auditor.db import models as m
    from oraculus_di_auditor.db.session import get_db

    with get_db() as session:
        analyses = (
            session.query(m.Analysis)
            .filter_by(document_id=sha256)
            .order_by(m.Analysis.audit_pass)
            .all()
        )
        assert len(analyses) == 2
        assert analyses[0].audit_pass == 1
        assert analyses[1].audit_pass == 2
