"""Tests for the multi-pass audit delta route (v3.9.3).

Exercises GET /api/v1/document/{document_id}/delta registered by
register_delta_routes().
"""

from __future__ import annotations

import datetime
import json
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from oraculus_di_auditor.db.models import Analysis, Anomaly, Base, Document
from oraculus_di_auditor.interface.routes.delta import register_delta_routes
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# ---------------------------------------------------------------------------
# In-memory DB fixtures
# ---------------------------------------------------------------------------

_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_SessionLocal = sessionmaker(bind=_ENGINE, autoflush=False, autocommit=False)


@pytest.fixture(autouse=True)
def _reset_db() -> Generator[None, None, None]:
    Base.metadata.create_all(_ENGINE)
    yield
    Base.metadata.drop_all(_ENGINE)


@pytest.fixture()
def session():
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# DB helper factories
# ---------------------------------------------------------------------------


def _make_doc(session, document_id: str | None = None) -> Document:
    doc = Document(
        document_id=document_id or str(uuid.uuid4()),
        matter_id="TEST-MATTER",
        source_filename="test.pdf",
        title="Test Document",
        jurisdiction="tulare",
        document_type="contract",
        created_at=datetime.datetime(2024, 1, 1, tzinfo=datetime.UTC),
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


def _make_analysis(
    session,
    document_id: str,
    audit_pass: int = 1,
    scalar_score: float | None = 0.80,
) -> Analysis:
    a = Analysis(
        document_id=document_id,
        audit_pass=audit_pass,
        analysis_timestamp=datetime.datetime(2024, 2, audit_pass, tzinfo=datetime.UTC),
        scalar_score=scalar_score,
        severity_score=0.6,
        engine_version="3.9.3",
        summary="Test pass",
        anomaly_count=0,
    )
    session.add(a)
    session.commit()
    session.refresh(a)
    return a


def _make_anomaly(
    session,
    analysis_id: int,
    anomaly_id: str,
    severity: str = "high",
    layer: str = "fiscal",
) -> Anomaly:
    anm = Anomaly(
        anomaly_id=anomaly_id,
        analysis_id=analysis_id,
        issue=f"Issue for {anomaly_id}",
        severity=severity,
        layer=layer,
        details_json=json.dumps({"note": "test"}),
    )
    session.add(anm)
    session.commit()
    session.refresh(anm)
    return anm


def _make_client(session) -> tuple[TestClient, any]:
    app = FastAPI()
    register_delta_routes(app)

    @contextmanager
    def _mock_db():
        yield session

    return TestClient(app, raise_server_exceptions=False), _mock_db


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestGetDocumentDelta:
    def test_no_analyses_returns_available_true_empty(self, session):
        doc = _make_doc(session)
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["available"] is True
        assert body["findings_added"] == []
        assert body["findings_removed"] == []
        assert body["finding_count_delta"] == 0

    def test_single_pass_compares_pass_to_itself(self, session):
        doc = _make_doc(session)
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        _make_anomaly(session, a1.id, "fiscal:finding-01")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["available"] is True
        assert body["pass_a"] == 1
        assert body["pass_b"] == 1
        assert body["finding_count_delta"] == 0
        assert body["findings_added"] == []
        assert body["findings_removed"] == []

    def test_new_finding_in_pass_b_shown_as_added(self, session):
        doc = _make_doc(session)
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        a2 = _make_analysis(session, doc.document_id, audit_pass=2)
        _make_anomaly(session, a1.id, "fiscal:finding-01")
        _make_anomaly(session, a2.id, "fiscal:finding-01")
        _make_anomaly(session, a2.id, "fiscal:finding-02")  # new in pass 2
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["finding_count_delta"] == 1
        added_ids = {f["anomaly_id"] for f in body["findings_added"]}
        assert "fiscal:finding-02" in added_ids
        assert body["findings_removed"] == []

    def test_resolved_finding_shown_as_removed(self, session):
        doc = _make_doc(session)
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        a2 = _make_analysis(session, doc.document_id, audit_pass=2)
        _make_anomaly(session, a1.id, "fiscal:finding-01")
        _make_anomaly(session, a1.id, "fiscal:finding-02")  # resolved in pass 2
        _make_anomaly(session, a2.id, "fiscal:finding-01")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["finding_count_delta"] == -1
        removed_ids = {f["anomaly_id"] for f in body["findings_removed"]}
        assert "fiscal:finding-02" in removed_ids
        assert body["findings_added"] == []

    def test_severity_change_shown_in_changed(self, session):
        doc = _make_doc(session)
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        a2 = _make_analysis(session, doc.document_id, audit_pass=2)
        _make_anomaly(session, a1.id, "fiscal:finding-01", severity="high")
        _make_anomaly(session, a2.id, "fiscal:finding-01", severity="critical")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["findings_changed"]) == 1
        c = body["findings_changed"][0]
        assert c["anomaly_id"] == "fiscal:finding-01"
        assert c["severity_from"] == "high"
        assert c["severity_to"] == "critical"

    def test_scalar_delta_computed_correctly(self, session):
        doc = _make_doc(session)
        _make_analysis(session, doc.document_id, audit_pass=1, scalar_score=0.60)
        _make_analysis(session, doc.document_id, audit_pass=2, scalar_score=0.80)
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["scalar_delta"] is not None
        assert abs(body["scalar_delta"] - 0.20) < 1e-5

    def test_explicit_pass_params_honoured(self, session):
        doc = _make_doc(session)
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        _make_analysis(session, doc.document_id, audit_pass=2)  # gap pass, no findings
        a3 = _make_analysis(session, doc.document_id, audit_pass=3)
        _make_anomaly(session, a1.id, "finding-only-in-pass1")
        _make_anomaly(session, a3.id, "finding-only-in-pass3")
        client, mock_db = _make_client(session)
        # Compare pass 1 to pass 3 explicitly (skipping pass 2).
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(
                f"/api/v1/document/{doc.document_id}/delta",
                params={"pass_a": 1, "pass_b": 3},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["pass_a"] == 1
        assert body["pass_b"] == 3
        added_ids = {f["anomaly_id"] for f in body["findings_added"]}
        removed_ids = {f["anomaly_id"] for f in body["findings_removed"]}
        assert "finding-only-in-pass3" in added_ids
        assert "finding-only-in-pass1" in removed_ids

    def test_severity_delta_computed(self, session):
        doc = _make_doc(session)
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        a2 = _make_analysis(session, doc.document_id, audit_pass=2)
        _make_anomaly(session, a1.id, "finding-01", severity="high")
        _make_anomaly(session, a2.id, "finding-01", severity="high")
        _make_anomaly(
            session, a2.id, "finding-02", severity="critical"
        )  # added critical
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["severity_delta"]["critical"] == 1
        assert body["severity_delta"]["high"] == 0

    def test_response_shape(self, session):
        doc = _make_doc(session)
        _make_analysis(session, doc.document_id, audit_pass=1)
        _make_analysis(session, doc.document_id, audit_pass=2)
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get(f"/api/v1/document/{doc.document_id}/delta")
        assert resp.status_code == 200
        body = resp.json()
        for key in (
            "available",
            "document_id",
            "pass_a",
            "pass_b",
            "analysis_a_id",
            "analysis_b_id",
            "scalar_delta",
            "finding_count_a",
            "finding_count_b",
            "finding_count_delta",
            "findings_added",
            "findings_removed",
            "findings_changed",
            "by_severity_a",
            "by_severity_b",
            "severity_delta",
        ):
            assert key in body

    def test_unknown_document_returns_available_true_empty(self, session):
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/document/NONEXISTENT-DOC-ID/delta")
        assert resp.status_code == 200
        body = resp.json()
        assert body["available"] is True
        assert body["findings_added"] == []
        assert body["findings_removed"] == []
        assert body["finding_count_a"] == 0
        assert body["finding_count_b"] == 0
