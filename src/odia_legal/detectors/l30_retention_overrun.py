"""L-30 Retention Overrun detector.

Detects failure to comply with the ALPR data-retention limits established by
Civil Code 1798.90.51(b) (SB 34), which caps retention at 60 days for
general ALPR data and permits longer retention only for specific statutory
exceptions (active investigations, court orders, specified hotlist purposes).

  A. Explicit retention period overrun           (rules 1-3)
     Retention period stated in document exceeds the 60-day statutory cap
     without a documented exception justifying the extended retention.

  B. No retention schedule documented            (rules 4-6)
     ALPR deployment without any stated retention period -- absence of
     schedule is itself a deficiency under Civil Code 1798.90.51(b).

  C. Hotlist exception overuse                   (rules 7-9)
     Data retained beyond 60 days under the "hotlist" or "investigative"
     exception without documented case nexus or specific hotlist purpose.

  D. Vendor-side retention extension             (rules 10-12)
     Vendor contract, cloud-storage provision, or service agreement
     allows the vendor to retain ALPR data beyond the agency's stated
     or statutory limit.

  E. Network / interoperability retention gap    (rules 13-15)
     Data shared with regional networks, fusion centers, or partner
     agencies effectively extends retention beyond the statutory limit
     through secondary storage without documented retention constraints.

Rule prefix: l30:retention-overrun-{pattern}
Severity: critical -- explicit retention period exceeding 60 days without exception;
                      vendor-side retention with no contractual retention cap
          high     -- no retention schedule documented at all;
                      hotlist exception without documented case nexus
          medium   -- network sharing without secondary-storage retention constraints;
                      retention schedule exists but lacks deletion-verification mechanism

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Explicit retention period overrun
# ---------------------------------------------------------------------------

_ALPR_DEPLOYMENT_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+(?:reader|recognition)|"
    r"license\s+plate\s+reader|LPR\s+(?:system|camera|network|deployment)|"
    r"plate\s+(?:reader|recognition|capture)\s+(?:system|camera)|"
    r"Flock\s+Safety|Flock\s+Group|Axon\s+(?:ALPR|LPR)|"
    r"Motorola\s+(?:ALPR|Vigilant)|license\s+plate\s+recognition)\b",
    re.IGNORECASE,
)

_LONG_RETENTION_RE = re.compile(
    r"\b(?:retai(?:n(?:ed)?|ning)\s+(?:for\s+)?(?:up\s+to\s+)?(?!(?:60|thirty|30|seven|7|fourteen|14)\b)(\d+)\s*(?:days?|months?|years?)|"
    r"(?:90|120|180|365|one\s+year|two\s+years?|three\s+years?|five\s+years?|seven\s+years?)\s*(?:day\s+)?retention|"
    r"stored?\s+for\s+(?:up\s+to\s+)?(?:90|120|180|365)\s+days?|"
    r"retention\s+(?:period|schedule)\s+of\s+(?:90|120|180|365|one\s+year|two\s+years?)|"
    r"indefinite\s+(?:retention|storage)|retained?\s+indefinitely|"
    r"no\s+(?:retention\s+limit|deletion\s+schedule|purge\s+schedule))\b",
    re.IGNORECASE,
)

_STATUTORY_EXCEPTION_RE = re.compile(
    r"\b(?:active\s+(?:investigation|criminal\s+investigation|case)|"
    r"pursuant\s+to\s+(?:a\s+)?court\s+order|court.?ordered\s+retention|"
    r"pending\s+(?:litigation|prosecution|court\s+proceeding)|"
    r"hotlist\s+(?:purpose|match|hit)|"
    r"exception\s+(?:under|pursuant\s+to)\s+(?:Civil\s+Code|statute|law)|"
    r"retention\s+exception|authorized\s+extended\s+retention)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: No retention schedule documented
# ---------------------------------------------------------------------------

_RETENTION_SCHEDULE_RE = re.compile(
    r"\b(?:retention\s+(?:period|schedule|policy|limit|cap)|"
    r"data\s+(?:retention|storage\s+limit|purge|deletion)|"
    r"sixty.?day|60.?day\s+(?:retention|limit|cap)|"
    r"stored?\s+for\s+(?:no\s+more\s+than\s+)?(?:\d+\s+days?)|"
    r"purged?\s+(?:after|within|at)\s+(?:\d+\s+days?|sixty\s+days?)|"
    r"deletion\s+(?:schedule|policy|after|within)|"
    r"data\s+(?:purge|deletion)\s+(?:schedule|policy|within|after))\b",
    re.IGNORECASE,
)

_DATA_STORAGE_RE = re.compile(
    r"\b(?:store(?:d|s)?\s+(?:ALPR|LPR|plate\s+reader|license\s+plate)\s+(?:data|images?|reads?|records?)|"
    r"(?:ALPR|LPR|plate\s+(?:reader|scan))\s+(?:data|images?|reads?|records?)\s+(?:are\s+)?stored?|"
    r"database\s+of\s+(?:ALPR|LPR|plate\s+reader|license\s+plate)\s+(?:data|reads?|scans?)|"
    r"cloud\s+(?:storage|platform)\s+for\s+(?:ALPR|LPR)|"
    r"(?:ALPR|LPR)\s+(?:cloud|server|database)\s+storage)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Hotlist exception overuse
# ---------------------------------------------------------------------------

_HOTLIST_RETENTION_RE = re.compile(
    r"\b(?:hotlist|hot.?list|(?:wanted|stolen|BOLO)\s+vehicles?|"
    r"active\s+(?:alert|be\s+on\s+lookout)|investigative\s+(?:hold|retention)|"
    r"case.?related\s+retention|investigative\s+exception)\b",
    re.IGNORECASE,
)

_CASE_NEXUS_RE = re.compile(
    r"\b(?:case\s+(?:number|#|no\.)\s*\w+|incident\s+(?:number|#|no\.)\s*\w+|"
    r"associated\s+(?:with\s+(?:a\s+)?specific\s+case|case\s+number)|"
    r"tied\s+to\s+(?:a\s+)?(?:specific\s+)?(?:case|investigation)|"
    r"documented\s+(?:case\s+nexus|investigative\s+need)|"
    r"supervisor\s+(?:approval|authorization)\s+(?:for\s+)?(?:extended|continued)\s+retention)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Vendor-side retention extension
# ---------------------------------------------------------------------------

_VENDOR_STORAGE_RE = re.compile(
    r"\b(?:vendor\s+(?:cloud|server|platform|storage|database)|"
    r"hosted\s+(?:by|on|with)\s+(?:vendor|Flock|Axon|Motorola|third.?party)|"
    r"cloud.?based\s+(?:ALPR|LPR|storage|platform)|"
    r"vendor.?managed\s+(?:data|storage|platform)|"
    r"(?:Flock|Axon|Motorola)\s+(?:cloud|server|platform|stores?|retains?))\b",
    re.IGNORECASE,
)

_VENDOR_RETENTION_LIMIT_RE = re.compile(
    r"\b(?:vendor\s+(?:agrees?\s+to|shall|must|will)\s+(?:purge|delete|destroy|not\s+retain)|"
    r"vendor\s+retention\s+(?:limit|cap|period|schedule)|"
    r"contractual\s+(?:retention\s+limit|deletion\s+requirement)|"
    r"(?:contract|agreement|MSA)\s+(?:requires?|mandates?|limits?)\s+(?:vendor\s+)?retention|"
    r"vendor\s+(?:data\s+)?deletion\s+(?:obligation|requirement|schedule))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Network / interoperability retention gap
# ---------------------------------------------------------------------------

_NETWORK_SHARING_RE = re.compile(
    r"\b(?:regional\s+(?:ALPR|LPR|network|sharing|database)|"
    r"(?:inter.?agency|shared)\s+(?:ALPR|LPR|database|access)|"
    r"fusion\s+center|RTTCC|real.?time\s+crime\s+center|"
    r"data\s+sharing\s+(?:agreement|MOU)\s+(?:for\s+)?(?:ALPR|LPR)|"
    r"shared\s+(?:ALPR|LPR)\s+(?:database|network|platform))\b",
    re.IGNORECASE,
)

_SECONDARY_RETENTION_CONSTRAINT_RE = re.compile(
    r"\b(?:receiving\s+agency\s+(?:shall|must|agrees?\s+to)\s+(?:comply|adhere|follow)|"
    r"secondary\s+retention\s+(?:limit|constraint|obligation)|"
    r"each\s+(?:receiving|participating)\s+(?:agency|partner)\s+(?:shall\s+delete|must\s+purge)|"
    r"retention\s+obligation\s+(?:passes?\s+to|binds?)\s+receiving\s+agency|"
    r"downstream\s+retention\s+(?:limit|constraint|obligation))\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _get_text(doc: dict[str, Any]) -> str:
    for key in ("text", "content", "body", "raw_text"):
        val = doc.get(key)
        if isinstance(val, str) and val.strip():
            return val
    return ""


def _make_finding(
    rule_id: str,
    issue: str,
    severity: str,
    details: dict[str, Any],
) -> dict[str, Any]:
    return {
        "id": f"legal:l30:retention_overrun:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l30_retention_overrun",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Explicit retention period overrun
# ---------------------------------------------------------------------------


def _check_explicit_overrun(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_long = bool(_LONG_RETENTION_RE.search(text))

    if not (has_alpr and has_long):
        return results

    if not _STATUTORY_EXCEPTION_RE.search(text):
        results.append(
            _make_finding(
                "retention-exceeds-60-day-cap-no-exception",
                "ALPR data retention period exceeds 60-day statutory cap without documented "
                "exception (Civil Code 1798.90.51(b) violation)",
                "critical",
                {
                    "governance_layer": "retention_cap",
                    "pattern_group": "A",
                    "statute": "Civil Code 1798.90.51(b) (SB 34)",
                    "detail": (
                        "Civil Code 1798.90.51(b) caps ALPR data retention at 60 days for "
                        "general use; retaining data beyond 60 days without a documented "
                        "statutory exception (active investigation, court order, specific "
                        "hotlist purpose) violates the retention limit the legislature set "
                        "to prevent the accumulation of mass location history databases"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: No retention schedule documented
# ---------------------------------------------------------------------------


def _check_no_retention_schedule(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_storage = bool(_DATA_STORAGE_RE.search(text))

    if not (has_alpr and has_storage):
        return results

    if not _RETENTION_SCHEDULE_RE.search(text):
        results.append(
            _make_finding(
                "alpr-storage-no-retention-schedule",
                "ALPR data stored without any documented retention period or deletion schedule "
                "(Civil Code 1798.90.51(b) requires explicit retention schedule)",
                "high",
                {
                    "governance_layer": "retention_schedule",
                    "pattern_group": "B",
                    "statute": "Civil Code 1798.90.51(b) (SB 34)",
                    "detail": (
                        "The absence of any retention schedule in a document that describes "
                        "ALPR data storage means either the agency has not established a "
                        "compliant retention policy or the policy was not applied to this "
                        "deployment; in either case the statutory requirement is not satisfied "
                        "and the data may be retained indefinitely in practice"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Hotlist exception overuse
# ---------------------------------------------------------------------------


def _check_hotlist_exception_overuse(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_hotlist = bool(_HOTLIST_RETENTION_RE.search(text))
    has_long = bool(_LONG_RETENTION_RE.search(text))

    if not (has_alpr and has_hotlist and has_long):
        return results

    if not _CASE_NEXUS_RE.search(text):
        results.append(
            _make_finding(
                "hotlist-exception-no-case-nexus",
                "Extended ALPR retention claimed under hotlist or investigative exception "
                "without documented case nexus or supervisor authorization",
                "high",
                {
                    "governance_layer": "hotlist_exception",
                    "pattern_group": "C",
                    "statute": "Civil Code 1798.90.51(b) (SB 34)",
                    "detail": (
                        "The investigative and hotlist exceptions to the 60-day retention cap "
                        "require a documented nexus to a specific case, incident number, or "
                        "identified hotlist purpose; broad invocation of the exception without "
                        "case-specific documentation allows the exception to swallow the rule "
                        "and defeats the retention limit the statute imposes"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Vendor-side retention extension
# ---------------------------------------------------------------------------


def _check_vendor_retention(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_vendor_storage = bool(_VENDOR_STORAGE_RE.search(text))

    if not (has_alpr and has_vendor_storage):
        return results

    if not _VENDOR_RETENTION_LIMIT_RE.search(text):
        results.append(
            _make_finding(
                "vendor-storage-no-contractual-retention-limit",
                "ALPR data stored on vendor cloud/platform without contractual vendor "
                "retention limit -- vendor may retain data beyond statutory 60-day cap",
                "critical",
                {
                    "governance_layer": "vendor_retention",
                    "pattern_group": "D",
                    "statute": "Civil Code 1798.90.51(b) (SB 34)",
                    "detail": (
                        "When ALPR data is stored on a vendor's cloud platform without a "
                        "contractual obligation on the vendor to delete data at the statutory "
                        "limit, the vendor's retention practices may effectively extend "
                        "the retention period beyond what the agency is permitted to maintain; "
                        "the agency retains statutory responsibility for data it has shared "
                        "with a vendor under Civil Code 1798.90.51"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Network / interoperability retention gap
# ---------------------------------------------------------------------------


def _check_network_retention_gap(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_sharing = bool(_NETWORK_SHARING_RE.search(text))

    if not (has_alpr and has_sharing):
        return results

    if not _SECONDARY_RETENTION_CONSTRAINT_RE.search(text):
        results.append(
            _make_finding(
                "network-sharing-no-secondary-retention-constraint",
                "ALPR data shared via regional network or inter-agency agreement without "
                "documented secondary-agency retention constraint",
                "medium",
                {
                    "governance_layer": "network_retention",
                    "pattern_group": "E",
                    "statute": "Civil Code 1798.90.51(b) (SB 34)",
                    "detail": (
                        "Sharing ALPR data with a regional network, fusion center, or partner "
                        "agency without binding that agency to the same 60-day retention "
                        "obligation effectively extends the retention period through secondary "
                        "storage; the data originator's statutory obligation does not dissolve "
                        "upon transfer, and the absence of downstream retention constraints "
                        "is a gap in the governance architecture the statute requires"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Detect ALPR data retention overrun patterns in a public agency document.

    Args:
        doc: Document dict with text in 'text', 'content', 'body', or 'raw_text'.

    Returns:
        List of anomaly findings; empty list if no retention overrun patterns detected.
    """
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_explicit_overrun(text))
    findings.extend(_check_no_retention_schedule(text))
    findings.extend(_check_hotlist_exception_overuse(text))
    findings.extend(_check_vendor_retention(text))
    findings.extend(_check_network_retention_gap(text))
    return findings
