"""File-level matter view routes (v3.9.3).

Exposes a single document's complete audit chain-of-custody:
  - Document provenance metadata (matter_id, source_filename, corpus_path,
    portal_url, jurisdiction, document_type)
  - Every audit pass (Analysis row) for that document, in chronological
    order, each with its severity distribution
  - All findings (Anomaly rows) across all passes, sortable by pass,
    severity, and layer
  - Matter search endpoint: given a partial matter_id or source_filename,
    returns matching Document rows

Endpoints
---------
    GET /api/v1/matter/{matter_id}
        Full matter view: provenance + all passes + all findings.

    GET /api/v1/matter/search
        Search for matters by matter_id prefix or source_filename fragment.

Fail-open: if the DB is unavailable the endpoints return a structurally
valid empty response so the UI degrades cleanly.
"""

from __future__ import annotations

import json
import logging
from typing import Any
from urllib.parse import unquote

logger = logging.getLogger(__name__)


def _parse_details(details_json: str | None) -> dict:
    """Safely deserialize a details_json text column into a dict."""
    if not details_json:
        return {}
    if isinstance(details_json, dict):
        return details_json
    try:
        parsed = json.loads(details_json)
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


try:
    from fastapi import APIRouter, Query

    _FASTAPI_AVAILABLE = True
except ImportError:
    _FASTAPI_AVAILABLE = False
    APIRouter = None  # type: ignore[assignment]
    Query = None  # type: ignore[assignment]


def register_matter_routes(app: Any) -> None:
    """Attach matter-view routes to a FastAPI application."""
    if not _FASTAPI_AVAILABLE:
        logger.warning("FastAPI not installed -- matter routes will not be registered.")
        return

    router = APIRouter(tags=["matter"])

    # -------------------------------------------------------------------
    # GET /api/v1/matter/search
    # Must be registered BEFORE /api/v1/matter/{matter_id} so FastAPI
    # does not capture "search" as a matter_id path segment.
    # -------------------------------------------------------------------
    @router.get("/api/v1/matter/search")
    async def search_matters(
        q: str = Query("", min_length=0),
        jurisdiction: str | None = None,
        limit: int = Query(25, ge=1, le=100),
    ) -> dict[str, Any]:
        """Search for matters by matter_id prefix or source_filename fragment.

        Returns up to ``limit`` Document rows whose matter_id starts with
        ``q`` (case-insensitive) OR whose source_filename contains ``q``.
        When ``q`` is empty, returns the most recently ingested documents.
        """
        empty: dict[str, Any] = {"items": [], "total": 0, "query": q}
        try:
            from sqlalchemy import func, or_

            from oraculus_di_auditor.db import models as db_models
            from oraculus_di_auditor.db.session import get_db
        except ImportError as exc:
            logger.warning("matter.search: DB layer unavailable (%s)", exc)
            return empty

        try:
            with get_db() as session:
                Document = db_models.Document  # noqa: N806
                base = session.query(Document)

                if jurisdiction:
                    base = base.filter(Document.jurisdiction == jurisdiction)

                if q:
                    term = f"%{q.lower()}%"
                    base = base.filter(
                        or_(
                            func.lower(Document.matter_id).like(term),
                            func.lower(Document.source_filename).like(term),
                            func.lower(Document.title).like(term),
                        )
                    )

                total = base.count()
                rows = base.order_by(Document.created_at.desc()).limit(limit).all()

                items = [
                    {
                        "document_id": d.document_id,
                        "matter_id": d.matter_id,
                        "source_filename": d.source_filename,
                        "corpus_path": d.corpus_path,
                        "portal_url": d.portal_url,
                        "title": d.title,
                        "jurisdiction": d.jurisdiction,
                        "document_type": d.document_type,
                        "created_at": (
                            d.created_at.isoformat() if d.created_at else None
                        ),
                    }
                    for d in rows
                ]
                return {"items": items, "total": total, "query": q}

        except Exception as exc:
            logger.exception("matter.search: query failed (%s)", exc)
            return empty

    # -------------------------------------------------------------------
    # GET /api/v1/matter/{matter_id}
    # matter_id may contain slashes (Drupal URL paths), so we accept
    # the whole remaining path and URL-decode it.
    # -------------------------------------------------------------------
    @router.get("/api/v1/matter/{matter_id:path}")
    async def get_matter(matter_id: str) -> dict[str, Any]:
        """Return the full chain-of-custody view for a single matter.

        Response shape::

            {
              "available": bool,
              "matter_id": str,
              "documents": [                     # usually one, may be many
                {
                  "document_id": str,
                  "matter_id": str,
                  "source_filename": str | null,
                  "corpus_path": str | null,
                  "portal_url": str | null,
                  "title": str,
                  "jurisdiction": str | null,
                  "document_type": str,
                  "created_at": str | null,
                  "passes": [                    # one entry per audit pass
                    {
                      "audit_pass": int,
                      "analysis_id": int,
                      "analysis_timestamp": str | null,
                      "scalar_score": float | null,
                      "severity_score": float | null,
                      "engine_version": str | null,
                      "summary": str | null,
                      "anomaly_count": int,
                      "by_severity": {
                        "critical": int,
                        "high": int,
                        "medium": int,
                        "low": int,
                      },
                      "findings": [              # all Anomaly rows for this pass
                        {
                          "id": int,
                          "anomaly_id": str,
                          "issue": str,
                          "severity": str,
                          "layer": str,
                          "details": dict,
                          "matter_id": str | null,
                        }
                      ],
                    }
                  ],
                }
              ],
              "total_passes": int,
              "total_findings": int,
              "by_severity": {"critical": int, "high": int, "medium": int, "low": int},
            }
        """
        decoded_id = unquote(matter_id)
        empty: dict[str, Any] = {
            "available": False,
            "matter_id": decoded_id,
            "documents": [],
            "total_passes": 0,
            "total_findings": 0,
            "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        }

        try:
            from oraculus_di_auditor.db import models as db_models
            from oraculus_di_auditor.db.session import get_db
        except ImportError as exc:
            logger.warning("matter.get_matter: DB layer unavailable (%s)", exc)
            return empty

        try:
            with get_db() as session:
                Document = db_models.Document  # noqa: N806
                Analysis = db_models.Analysis  # noqa: N806
                Anomaly = db_models.Anomaly  # noqa: N806

                docs = (
                    session.query(Document)
                    .filter(Document.matter_id == decoded_id)
                    .order_by(Document.created_at.asc())
                    .all()
                )

                if not docs:
                    return {**empty, "available": True}

                total_passes = 0
                total_findings = 0
                global_sev: dict[str, int] = {
                    "critical": 0,
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                }
                docs_out = []

                for d in docs:
                    analyses = (
                        session.query(Analysis)
                        .filter(Analysis.document_id == d.document_id)
                        .order_by(
                            Analysis.audit_pass.asc(), Analysis.analysis_timestamp.asc()
                        )
                        .all()
                    )

                    passes_out = []
                    for a in analyses:
                        anomalies = (
                            session.query(Anomaly)
                            .filter(Anomaly.analysis_id == a.id)
                            .order_by(Anomaly.severity.asc())
                            .all()
                        )

                        pass_sev: dict[str, int] = {
                            "critical": 0,
                            "high": 0,
                            "medium": 0,
                            "low": 0,
                        }
                        findings_out = []
                        for anm in anomalies:
                            key = (anm.severity or "").lower()
                            if key in pass_sev:
                                pass_sev[key] += 1
                                global_sev[key] += 1
                            findings_out.append(
                                {
                                    "id": anm.id,
                                    "anomaly_id": anm.anomaly_id or "",
                                    "issue": anm.issue or "",
                                    "severity": anm.severity or "",
                                    "layer": anm.layer or "",
                                    "details": _parse_details(anm.details_json),
                                    "matter_id": anm.matter_id,
                                }
                            )

                        total_findings += len(findings_out)
                        passes_out.append(
                            {
                                "audit_pass": a.audit_pass or 1,
                                "analysis_id": a.id,
                                "analysis_timestamp": (
                                    a.analysis_timestamp.isoformat()
                                    if a.analysis_timestamp
                                    else None
                                ),
                                "scalar_score": (
                                    float(a.scalar_score)
                                    if a.scalar_score is not None
                                    else None
                                ),
                                "severity_score": (
                                    float(a.severity_score)
                                    if a.severity_score is not None
                                    else None
                                ),
                                "engine_version": a.engine_version,
                                "summary": a.summary,
                                "anomaly_count": len(findings_out),
                                "by_severity": pass_sev,
                                "findings": findings_out,
                            }
                        )

                    total_passes += len(passes_out)
                    docs_out.append(
                        {
                            "document_id": d.document_id,
                            "matter_id": d.matter_id,
                            "source_filename": d.source_filename,
                            "corpus_path": d.corpus_path,
                            "portal_url": d.portal_url,
                            "title": d.title,
                            "jurisdiction": d.jurisdiction,
                            "document_type": d.document_type,
                            "created_at": (
                                d.created_at.isoformat() if d.created_at else None
                            ),
                            "passes": passes_out,
                        }
                    )

                return {
                    "available": True,
                    "matter_id": decoded_id,
                    "documents": docs_out,
                    "total_passes": total_passes,
                    "total_findings": total_findings,
                    "by_severity": global_sev,
                }

        except Exception as exc:
            logger.exception(
                "matter.get_matter: query failed for matter_id=%r (%s)",
                decoded_id,
                exc,
            )
            return empty

    app.include_router(router)
