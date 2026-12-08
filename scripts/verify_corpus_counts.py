"""D-05 Corpus Verification Script.

Queries oraculus_audit.db to produce an authoritative corpus count snapshot
against the live findings table.  Run while the backend is quiescent.

Usage:
    python scripts/verify_corpus_counts.py [--db PATH]

Output:
    data/verification/corpus_counts_<YYYY-MM-DD>.json
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

_DEFAULT_DB = Path("oraculus_audit.db")
_OUTPUT_DIR = Path("data") / "verification"

_SQL_SUMMARY = """
SELECT
    COUNT(DISTINCT d.document_id)                               AS total_documents,
    COUNT(an.id)                                                AS total_findings,
    SUM(CASE WHEN an.severity = 'critical' THEN 1 ELSE 0 END)  AS critical_count,
    SUM(CASE WHEN an.severity = 'high'     THEN 1 ELSE 0 END)  AS high_count,
    SUM(CASE WHEN an.severity = 'medium'   THEN 1 ELSE 0 END)  AS medium_count,
    SUM(CASE WHEN an.severity = 'low'      THEN 1 ELSE 0 END)  AS low_count,
    COUNT(DISTINCT d.jurisdiction)                              AS jurisdictions,
    MAX(a.analysis_timestamp)                                   AS most_recent_ingest
FROM anomalies  an
JOIN analyses   a  ON an.analysis_id = a.id
JOIN documents  d  ON a.document_id  = d.document_id;
"""

_SQL_BY_JURISDICTION = """
SELECT
    d.jurisdiction,
    COUNT(DISTINCT d.document_id)                               AS documents,
    COUNT(an.id)                                                AS findings,
    SUM(CASE WHEN an.severity = 'critical' THEN 1 ELSE 0 END)  AS critical
FROM anomalies  an
JOIN analyses   a  ON an.analysis_id = a.id
JOIN documents  d  ON a.document_id  = d.document_id
GROUP BY d.jurisdiction
ORDER BY findings DESC;
"""

_SQL_BY_LAYER = """
SELECT
    an.layer,
    COUNT(*)                                                    AS findings,
    SUM(CASE WHEN an.severity = 'critical' THEN 1 ELSE 0 END)  AS critical
FROM anomalies an
GROUP BY an.layer
ORDER BY findings DESC;
"""

_SQL_TOTAL_INGESTED = "SELECT COUNT(*) FROM documents;"

_KNOWN_SNAPSHOTS = {
    "gca_oct29": {
        "findings": 148349,
        "documents": 38950,
        "note": "GCA synthesis snapshot 2026-10-29",
    },
    "b13_index_nov01": {
        "documents": 81309,
        "findings": 271245,
        "note": "B-13 HybridRetriever index rebuild 2026-11-01",
    },
    "live_nov06": {
        "findings": 212838,
        "documents": 65108,
        "jurisdictions": 17,
        "note": "DOCX V1.0 live DB as of 2026-11-06",
    },
}


def _connect(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}\n"
            "Ensure oraculus_audit.db is present in the working directory "
            "or pass --db with the correct path."
        )
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def _run_query(conn: sqlite3.Connection, sql: str) -> list[dict]:
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    return [dict(row) for row in rows]


def _build_report(conn: sqlite3.Connection) -> dict:
    summary = _run_query(conn, _SQL_SUMMARY)[0]
    total_ingested = conn.cursor().execute(_SQL_TOTAL_INGESTED).fetchone()[0]
    summary["total_documents_ingested"] = total_ingested
    by_jurisdiction = _run_query(conn, _SQL_BY_JURISDICTION)
    by_layer = _run_query(conn, _SQL_BY_LAYER)

    discrepancy_notes: list[str] = []
    live = _KNOWN_SNAPSHOTS["live_nov06"]
    if summary["total_findings"] != live["findings"]:
        discrepancy_notes.append(
            f"findings differ from live_nov06 snapshot: "
            f"current={summary['total_findings']} vs snapshot={live['findings']}"
        )
    if summary["total_documents"] != live["documents"]:
        discrepancy_notes.append(
            f"documents differ from live_nov06 snapshot: "
            f"current={summary['total_documents']} vs snapshot={live['documents']}"
        )

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "summary": summary,
        "by_jurisdiction": by_jurisdiction,
        "by_layer": by_layer,
        "known_snapshots": _KNOWN_SNAPSHOTS,
        "discrepancy_notes": discrepancy_notes,
        "d05_status": "RESOLVED" if not discrepancy_notes else "DISCREPANCY_FOUND",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="D-05 corpus count verification")
    parser.add_argument(
        "--db", type=Path, default=_DEFAULT_DB, help="Path to oraculus_audit.db"
    )
    args = parser.parse_args()

    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    conn = _connect(args.db)
    try:
        report = _build_report(conn)
    finally:
        conn.close()

    today = datetime.now(UTC).date().isoformat()
    out_path = _OUTPUT_DIR / f"corpus_counts_{today}.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)

    print(f"D-05 verification complete -> {out_path}")
    print(f"  total_documents : {report['summary']['total_documents']}")
    print(f"  total_findings  : {report['summary']['total_findings']}")
    print(f"  critical        : {report['summary']['critical_count']}")
    print(f"  jurisdictions   : {report['summary']['jurisdictions']}")
    print(f"  d05_status      : {report['d05_status']}")
    if report["discrepancy_notes"]:
        print("  DISCREPANCIES:")
        for note in report["discrepancy_notes"]:
            print(f"    - {note}")


if __name__ == "__main__":
    main()
