"""Tests for the matter view route (v3.9.3).

Exercises the two endpoints registered by register_matter_routes():
  GET /api/v1/matter/search
  GET /api/v1/matter/{matter_id}

Uses an in-memory SQLite database via SQLAlchemy so the tests are fully
self-contained and do not touch oraculus_audit.db.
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
from oraculus_di_auditor.interface.routes.matter import register_matter_routes
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# ---------------------------------------------------------------------------
# In-memory DB fixtures
# StaticPool forces all connections to share the same underlying sqlite
# connection so that Base.metadata.create_all() and the session fixture
# see the same in-memory database.
# ---------------------------------------------------------------------------

_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_SessionLocal = sessionmaker(bind=_ENGINE, autoflush=False, autocommit=False)


@pytest.fixture(autouse=True)
def _reset_db() -> Generator[None, None, None]:
    """Create all tables before each test, drop them after."""
    Base.metadata.create_all(_ENGINE)
    yield
    Base.metadata.drop_all(_ENGINE)


@pytest.fixture()
def session():
    """Return a fresh DB session for a test."""
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# DB helper factories
# ---------------------------------------------------------------------------


def _make_doc(
    session,
    matter_id: str = "MATTER-001",
    source_filename: str | None = "report.pdf",
    title: str = "Test Document",
    jurisdiction: str | None = "tulare",
    document_type: str = "contract",
) -> Document:
    doc = Document(
        document_id=str(uuid.uuid4()),
        matter_id=matter_id,
        source_filename=source_filename,
        corpus_path=f"/corpus/{source_filename}" if source_filename else None,
        portal_url="https://portal.example.gov/item/1",
        title=title,
        jurisdiction=jurisdiction,
        document_type=document_type,
        created_at=datetime.datetime(2024, 1, 15, tzinfo=datetime.UTC),
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


def _make_analysis(
    session,
    document_id: str,
    audit_pass: int = 1,
    scalar_score: float = 0.75,
) -> Analysis:
    analysis = Analysis(
        document_id=document_id,
        audit_pass=audit_pass,
        analysis_timestamp=datetime.datetime(2024, 2, 1, tzinfo=datetime.UTC),
        scalar_score=scalar_score,
        severity_score=0.6,
        engine_version="3.9.3",
        summary="Test pass summary",
        anomaly_count=0,
    )
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return analysis


def _make_anomaly(
    session,
    analysis_id: int,
    severity: str = "high",
    layer: str = "fiscal",
    matter_id: str | None = "MATTER-001",
) -> Anomaly:
    anm = Anomaly(
        anomaly_id=f"fiscal:test-finding-{uuid.uuid4().hex[:8]}",
        analysis_id=analysis_id,
        matter_id=matter_id,
        issue="Test finding issue",
        severity=severity,
        layer=layer,
        details_json=json.dumps({"note": "test"}),
    )
    session.add(anm)
    session.commit()
    session.refresh(anm)
    return anm


def _make_client(session) -> TestClient:
    """Build a FastAPI TestClient with get_db patched to our in-memory session."""
    app = FastAPI()
    register_matter_routes(app)

    @contextmanager
    def _mock_db():
        yield session

    client = TestClient(app, raise_server_exceptions=False)
    return client, _mock_db


# ---------------------------------------------------------------------------
# Tests: GET /api/v1/matter/search
# ---------------------------------------------------------------------------


class TestMatterSearch:
    def test_search_by_matter_id(self, session):
        _make_doc(session, matter_id="MATTER-001", title="Resolution 2024-01")
        _make_doc(session, matter_id="MATTER-002", title="Budget Report")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": "MATTER-001"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] >= 1
        assert any(item["matter_id"] == "MATTER-001" for item in body["items"])

    def test_search_by_filename(self, session):
        _make_doc(session, source_filename="budget_2024.pdf", matter_id="M-100")
        _make_doc(session, source_filename="contract_q3.pdf", matter_id="M-200")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": "budget"})
        assert resp.status_code == 200
        body = resp.json()
        assert any(
            "budget" in (item["source_filename"] or "").lower()
            for item in body["items"]
        )

    def test_search_by_title(self, session):
        _make_doc(session, title="Flock Safety Contract 2024", matter_id="FLOCK-001")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": "flock safety"})
        assert resp.status_code == 200
        body = resp.json()
        assert any("flock" in item["title"].lower() for item in body["items"])

    def test_empty_query_returns_recent(self, session):
        _make_doc(session, matter_id="RECENT-1")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": ""})
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body["items"], list)
        assert body["total"] >= 1

    def test_no_match_returns_empty(self, session):
        _make_doc(session, matter_id="NOMATCH-99")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": "ZZZZZNOTFOUND"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 0
        assert body["items"] == []

    def test_search_response_shape(self, session):
        _make_doc(session, matter_id="SHAPE-TEST")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": "SHAPE-TEST"})
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert "total" in body
        assert "query" in body
        item = body["items"][0]
        for key in (
            "document_id",
            "matter_id",
            "source_filename",
            "title",
            "jurisdiction",
        ):
            assert key in item

    def test_search_route_takes_precedence_over_matter_id_path(self, session):
        """'search' must not be captured as a matter_id."""
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/search", params={"q": "test"})
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert "total" in body


# ---------------------------------------------------------------------------
# Tests: GET /api/v1/matter/{matter_id}
# ---------------------------------------------------------------------------


class TestGetMatter:
    def test_returns_available_true_for_known_matter(self, session):
        doc = _make_doc(session, matter_id="TEST-MATTER")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/TEST-MATTER")
        assert resp.status_code == 200
        body = resp.json()
        assert body["available"] is True
        assert body["matter_id"] == "TEST-MATTER"
        assert len(body["documents"]) == 1
        assert body["documents"][0]["document_id"] == doc.document_id

    def test_returns_empty_for_unknown_matter(self, session):
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/NONEXISTENT-9999")
        assert resp.status_code == 200
        body = resp.json()
        assert body["available"] is True
        assert body["documents"] == []
        assert body["total_findings"] == 0

    def test_includes_audit_passes(self, session):
        doc = _make_doc(session, matter_id="PASS-MATTER")
        _make_analysis(session, doc.document_id, audit_pass=1)
        _make_analysis(session, doc.document_id, audit_pass=2)
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/PASS-MATTER")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_passes"] == 2
        assert len(body["documents"][0]["passes"]) == 2

    def test_includes_findings_in_pass(self, session):
        doc = _make_doc(session, matter_id="FINDINGS-MATTER")
        analysis = _make_analysis(session, doc.document_id, audit_pass=1)
        _make_anomaly(session, analysis.id, severity="critical", layer="fiscal")
        _make_anomaly(session, analysis.id, severity="high", layer="legal")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/FINDINGS-MATTER")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_findings"] == 2
        assert body["by_severity"]["critical"] == 1
        assert body["by_severity"]["high"] == 1
        passes = body["documents"][0]["passes"]
        assert len(passes[0]["findings"]) == 2

    def test_severity_aggregation_across_passes(self, session):
        doc = _make_doc(session, matter_id="MULTI-PASS-SEV")
        a1 = _make_analysis(session, doc.document_id, audit_pass=1)
        a2 = _make_analysis(session, doc.document_id, audit_pass=2)
        _make_anomaly(session, a1.id, severity="critical")
        _make_anomaly(session, a2.id, severity="high")
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/MULTI-PASS-SEV")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_findings"] == 2
        assert body["by_severity"]["critical"] == 1
        assert body["by_severity"]["high"] == 1

    def test_response_shape(self, session):
        doc = _make_doc(session, matter_id="SHAPE-MATTER")
        analysis = _make_analysis(session, doc.document_id, audit_pass=1)
        _make_anomaly(session, analysis.id)
        client, mock_db = _make_client(session)
        with patch("oraculus_di_auditor.db.session.get_db", mock_db):
            resp = client.get("/api/v1/matter/SHAPE-MATTER")
        assert resp.status_code == 200
        body = resp.json()
        for key in (
            "available",
            "matter_id",
            "documents",
            "total_passes",
            "total_findings",
            "by_severity",
        ):  # noqa: E501
            assert key in body
        doc_obj = body["documents"][0]
        for key in (
            "document_id",
            "matter_id",
            "source_filename",
            "portal_url",
            "title",
            "jurisdiction",
            "document_type",
            "created_at",
            "passes",
        ):
            assert key in doc_obj
        pass_obj = doc_obj["passes"][0]
        for key in (
            "audit_pass",
            "analysis_id",
            "analysis_timestamp",
            "scalar_score",
            "anomaly_count",
            "by_severity",
            "findings",
        ):
            assert key in pass_obj
        finding = pass_obj["findings"][0]
        for key in (
            "id",
            "anomaly_id",
            "issue",
            "severity",
            "layer",
            "details",
            "matter_id",
        ):
            assert key in finding
