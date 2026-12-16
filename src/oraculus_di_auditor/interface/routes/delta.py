"""Multi-pass audit delta routes (v3.9.3).

Exposes the finding diff between two consecutive (or arbitrary) audit passes
for a single document:

    GET /api/v1/document/{document_id}/delta
        Query params:
            pass_a   int  (defaults to N-1, i.e. second-to-last pass)
            pass_b   int  (defaults to N,   i.e. latest pass)

Response shape::

    {
      "available": bool,
      "document_id": str,
      "pass_a": int,
      "pass_b": int,
      "analysis_a_id": int | null,
      "analysis_b_id": int | null,
      "scalar_delta": float | null,       # score_b - score_a
      "finding_count_a": int,
      "finding_count_b": int,
      "finding_count_delta": int,         # count_b - count_a
      "findings_added": [...],            # in B but not A (by anomaly_id)
      "findings_removed": [...],          # in A but not B (by anomaly_id)
      "findings_changed": [               # severity changed between passes
        {"anomaly_id": str, "issue": str,
         "severity_from": str, "severity_to": str}
      ],
      "by_severity_a": {"critical": int, ...},
      "by_severity_b": {"critical": int, ...},
      "severity_delta": {"critical": int, ...},  # b - a (negative = improvement)
    }

Fail-open: DB unavailability returns available:False with zero counts.
"""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

try:
    from fastapi import APIRouter, Query

    _FASTAPI_AVAILABLE = True
except ImportError:
    _FASTAPI_AVAILABLE = False
    APIRouter = None  # type: ignore[assignment]
    Query = None  # type: ignore[assignment]


def _parse_details(details_json: str | None) -> dict:
    if not details_json:
        return {}
    if isinstance(details_json, dict):
        return details_json
    try:
        parsed = json.loads(details_json)
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _sev_zero() -> dict[str, int]:
    return {"critical": 0, "high": 0, "medium": 0, "low": 0}


def _count_sev(findings: list[dict]) -> dict[str, int]:
    out = _sev_zero()
    for f in findings:
        key = (f.get("severity") or "").lower()
        if key in out:
            out[key] += 1
    return out


def register_delta_routes(app: Any) -> None:
    """Attach delta routes to a FastAPI application."""
    if not _FASTAPI_AVAILABLE:
        logger.warning("FastAPI not installed -- delta routes will not be registered.")
        return

    router = APIRouter(tags=["delta"])

    @router.get("/api/v1/document/{document_id}/delta")
    async def get_document_delta(
        document_id: str,
        pass_a: int | None = Query(None, ge=1),
        pass_b: int | None = Query(None, ge=1),
    ) -> dict[str, Any]:
        """Return the finding diff between two audit passes for a document.

        When ``pass_a`` and ``pass_b`` are omitted, defaults to the two most
        recent passes (N-1 and N).  When only one pass exists, returns an
        empty diff with both pass fields set to that pass number.
        """
        empty: dict[str, Any] = {
            "available": False,
            "document_id": document_id,
            "pass_a": pass_a or 1,
            "pass_b": pass_b or 1,
            "analysis_a_id": None,
            "analysis_b_id": None,
            "scalar_delta": None,
            "finding_count_a": 0,
            "finding_count_b": 0,
            "finding_count_delta": 0,
            "findings_added": [],
            "findings_removed": [],
            "findings_changed": [],
            "by_severity_a": _sev_zero(),
            "by_severity_b": _sev_zero(),
            "severity_delta": _sev_zero(),
        }

        try:
            from oraculus_di_auditor.db import models as db_models
            from oraculus_di_auditor.db.session import get_db
        except ImportError as exc:
            logger.warning("delta.get_document_delta: DB layer unavailable (%s)", exc)
            return empty

        try:
            with get_db() as session:
                Analysis = db_models.Analysis  # noqa: N806
                Anomaly = db_models.Anomaly  # noqa: N806

                # Fetch all analyses for this document ordered by pass then timestamp.
                all_analyses = (
                    session.query(Analysis)
                    .filter(Analysis.document_id == document_id)
                    .order_by(
                        Analysis.audit_pass.asc(), Analysis.analysis_timestamp.asc()
                    )
                    .all()
                )

                if not all_analyses:
                    return {**empty, "available": True}

                # Resolve which passes to compare.
                pass_numbers = sorted({a.audit_pass or 1 for a in all_analyses})

                if pass_a is None and pass_b is None:
                    # Default: two most recent distinct passes.
                    if len(pass_numbers) >= 2:
                        resolved_a, resolved_b = pass_numbers[-2], pass_numbers[-1]
                    else:
                        resolved_a = resolved_b = pass_numbers[-1]
                else:
                    resolved_a = pass_a or pass_numbers[0]
                    resolved_b = pass_b or pass_numbers[-1]

                def _latest_analysis(pass_num: int) -> Any:
                    candidates = [
                        a for a in all_analyses if (a.audit_pass or 1) == pass_num
                    ]
                    return candidates[-1] if candidates else None

                analysis_a = _latest_analysis(resolved_a)
                analysis_b = _latest_analysis(resolved_b)

                def _load_findings(analysis: Any) -> list[dict]:
                    if analysis is None:
                        return []
                    rows = (
                        session.query(Anomaly)
                        .filter(Anomaly.analysis_id == analysis.id)
                        .all()
                    )
                    return [
                        {
                            "id": r.id,
                            "anomaly_id": r.anomaly_id or "",
                            "issue": r.issue or "",
                            "severity": r.severity or "",
                            "layer": r.layer or "",
                            "details": _parse_details(r.details_json),
                            "matter_id": r.matter_id,
                        }
                        for r in rows
                    ]

                findings_a = _load_findings(analysis_a)
                findings_b = _load_findings(analysis_b)

                ids_a = {f["anomaly_id"] for f in findings_a if f["anomaly_id"]}
                ids_b = {f["anomaly_id"] for f in findings_b if f["anomaly_id"]}

                added = [f for f in findings_b if f["anomaly_id"] in ids_b - ids_a]
                removed = [f for f in findings_a if f["anomaly_id"] in ids_a - ids_b]

                map_a = {f["anomaly_id"]: f for f in findings_a if f["anomaly_id"]}
                map_b = {f["anomaly_id"]: f for f in findings_b if f["anomaly_id"]}
                changed = [
                    {
                        "anomaly_id": aid,
                        "issue": map_b[aid]["issue"],
                        "severity_from": map_a[aid]["severity"],
                        "severity_to": map_b[aid]["severity"],
                    }
                    for aid in ids_a & ids_b
                    if map_a[aid]["severity"] != map_b[aid]["severity"]
                ]

                sev_a = _count_sev(findings_a)
                sev_b = _count_sev(findings_b)
                sev_delta = {k: sev_b[k] - sev_a[k] for k in sev_a}

                scalar_a = (
                    float(analysis_a.scalar_score)
                    if analysis_a and analysis_a.scalar_score is not None
                    else None
                )
                scalar_b = (
                    float(analysis_b.scalar_score)
                    if analysis_b and analysis_b.scalar_score is not None
                    else None
                )
                scalar_delta = (
                    round(scalar_b - scalar_a, 6)
                    if scalar_a is not None and scalar_b is not None
                    else None
                )

                return {
                    "available": True,
                    "document_id": document_id,
                    "pass_a": resolved_a,
                    "pass_b": resolved_b,
                    "analysis_a_id": analysis_a.id if analysis_a else None,
                    "analysis_b_id": analysis_b.id if analysis_b else None,
                    "scalar_delta": scalar_delta,
                    "finding_count_a": len(findings_a),
                    "finding_count_b": len(findings_b),
                    "finding_count_delta": len(findings_b) - len(findings_a),
                    "findings_added": added,
                    "findings_removed": removed,
                    "findings_changed": changed,
                    "by_severity_a": sev_a,
                    "by_severity_b": sev_b,
                    "severity_delta": sev_delta,
                }

        except Exception as exc:
            logger.exception(
                "delta.get_document_delta: query failed for document_id=%r (%s)",
                document_id,
                exc,
            )
            return empty

    app.include_router(router)
