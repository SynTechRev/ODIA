"""L-11 CPRA Refusal Pattern detector.

Implements Schwartz Monell Element One: citizen complaints with failure to
investigate.  Detects five refusal-pattern clusters in public-agency CPRA
response documents:

  A. Alert governance inconsistency  (rules 1-3)
     Policy / governance alerts referenced without documented corrective action
     or training follow-through.

  B. Subpoena insulation pattern     (rules 4-6)
     Subpoena production routed through a supervisory layer that bypasses IA
     review -- structural analog to the Magana directive.

  C. Outside-counsel defensive posture (rules 7-9)
     Outside counsel interposed between the CPRA requester and the agency,
     consistent with HP&B-style defensive management.

  D. Production gap                  (rules 10-12)
     "No responsive records" claims where document context contradicts
     completeness.

  E. Pretextual exemption invocation (rules 13-16)
     Statutory exemptions applied to record categories they do not facially
     cover.

Rule prefix: l11:cpra-refusal-{pattern}
Severity: critical -- alert governance absent with documented complaints
          high     -- subpoena insulation; production gap contradiction
          medium   -- outside-counsel deflection; policy mismatch
          low      -- marginal exemption stretch (arguable, not conclusive)

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Alert governance inconsistency
# ---------------------------------------------------------------------------

_ALERT_REF_RE = re.compile(
    r"\b(?:alert\s*#?\s*\d+|governance\s+alert|policy\s+alert|directive\s+#?\s*\d+|"
    r"alert\s+directive|standing\s+order\s+#?\s*\d+)\b",
    re.IGNORECASE,
)

_CORRECTIVE_ACTION_RE = re.compile(
    r"\b(?:corrective\s+action|remediation|policy\s+update|revised?\s+policy|"
    r"training\s+completed?|implementation\s+plan|compliance\s+review)\b",
    re.IGNORECASE,
)

_TRAINING_RECORD_RE = re.compile(
    r"\b(?:training\s+record|training\s+log|training\s+completion|"
    r"officer\s+training|staff\s+training|training\s+date)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: Subpoena insulation
# ---------------------------------------------------------------------------

_SUBPOENA_RE = re.compile(
    r"\b(?:subpoena|subpoenaed?|subpoenas|court\s+order(?:ed)?|judicial\s+order)\b",
    re.IGNORECASE,
)

_IA_REVIEW_RE = re.compile(
    r"\b(?:internal\s+affairs?|IA\s+review|IA\s+referral|IA\s+investigation|"
    r"professional\s+standards?|office\s+of\s+inspector|OIG|OIS\s+review)\b",
    re.IGNORECASE,
)

_BLANKET_ROUTING_RE = re.compile(
    r"\b(?:all\s+(?:such\s+)?requests?\s+(?:shall\s+)?(?:be\s+)?(?:routed?|directed?|forwarded?)\s+(?:to|through)|"
    r"centralized?\s+production|single\s+point\s+of\s+(?:contact|production)|"
    r"routed?\s+through\s+(?:the\s+)?(?:chief|director|supervisor|captain|commander))\b",
    re.IGNORECASE,
)

_LEGAL_BASIS_RE = re.compile(
    r"\b(?:pursuant\s+to|under\s+(?:section|§|government\s+code)|"
    r"as\s+required\s+by|in\s+accordance\s+with\s+(?:section|§|gov\.\s*code)|"
    r"gov(?:ernment)?\s+code\s+§?\s*\d+|evidence\s+code\s+§?\s*\d+)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Outside-counsel defensive posture
# ---------------------------------------------------------------------------

_OUTSIDE_COUNSEL_RE = re.compile(
    r"\b(?:outside\s+counsel|retained\s+counsel|firm\s+of\s+record|"
    r"city\s+attorney(?:\s+response)?|county\s+counsel(?:\s+response)?|"
    r"risk\s+management\s+counsel|litigation\s+hold|litigation\s+counsel)\b",
    re.IGNORECASE,
)

_CPRA_CONTEXT_RE = re.compile(
    r"\b(?:california\s+public\s+records|cpra|public\s+records\s+request|"
    r"government\s+code\s+(?:7920|6250)|records\s+request)\b",
    re.IGNORECASE,
)

_DIRECT_RESPONSE_RE = re.compile(
    r"\b(?:records\s+custodian|custodian\s+of\s+records|clerk\s+of\s+(?:the\s+)?(?:board|court)|"
    r"records\s+manager|public\s+records\s+coordinator|CPRA\s+coordinator)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Production gap
# ---------------------------------------------------------------------------

_NO_RECORDS_RE = re.compile(
    r"\b(?:no\s+responsive\s+records?|no\s+records?\s+(?:exist|found|located|identified|were\s+found)|"
    r"no\s+documents?\s+(?:exist|found|were\s+found|were\s+located)|"
    r"search\s+(?:revealed?|yielded?|returned?|produced?)\s+no|"
    r"did\s+not\s+locate\s+any)\b",
    re.IGNORECASE,
)

_VENDOR_CONTRACT_RE = re.compile(
    r"\b(?:vendor|contract(?:or)?|master\s+service\s+agreement|MSA|purchase\s+order|"
    r"invoice|statement\s+of\s+work|SOW|RFP|RFQ|bid\s+award|sole\s+source)\b",
    re.IGNORECASE,
)

_PROGRAM_NAME_RE = re.compile(
    r"\b(?:program|project|initiative|deployment|pilot|system(?:\s+integration)?|"
    r"platform|technology\s+(?:acquisition|deployment|contract))\b",
    re.IGNORECASE,
)

_SCOPE_NARROWING_RE = re.compile(
    r"\b(?:limited\s+(?:our\s+)?search\s+to|narrowed?\s+(?:the\s+)?scope|"
    r"interpreted\s+(?:your\s+)?request\s+as|construed?\s+(?:the\s+)?request|"
    r"searched\s+only|only\s+searched?)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Pretextual exemption invocation
# ---------------------------------------------------------------------------

_PERSONNEL_EXEMPTION_RE = re.compile(
    r"\b(?:peace\s+officer\s+personnel\s+(?:file|record)|penal\s+code\s+832\.7|"
    r"832\.7|POBR|peace\s+officer\s+privacy|officer\s+personnel\s+information)\b",
    re.IGNORECASE,
)

_FINANCIAL_PROCUREMENT_RE = re.compile(
    r"\b(?:procurement|contract|vendor|invoice|purchase\s+order|expenditure|"
    r"budget|appropriation|fiscal|financial\s+record|audit\s+report)\b",
    re.IGNORECASE,
)

_DELIBERATIVE_EXEMPTION_RE = re.compile(
    r"\b(?:deliberative\s+process|pre-decisional|predecisional|attorney.client|"
    r"attorney\s+work\s+product|work\s+product\s+doctrine)\b",
    re.IGNORECASE,
)

_FINAL_DECISION_RE = re.compile(
    r"\b(?:final\s+(?:decision|order|determination|action)|adopted|approved\s+by|"
    r"board\s+(?:vote|action|resolution|minutes)|council\s+(?:vote|action|resolution))\b",
    re.IGNORECASE,
)

_LE_INVESTIGATION_EXEMPTION_RE = re.compile(
    r"\b(?:law\s+enforcement\s+investigation|investigative\s+record|7923\.600|"
    r"6254\s*\(\s*f\s*\)|ongoing\s+investigation|active\s+investigation|"
    r"pending\s+investigation)\b",
    re.IGNORECASE,
)

_CASE_CLOSED_RE = re.compile(
    r"\b(?:case\s+closed|investigation\s+(?:closed|completed?|concluded?)|"
    r"no\s+further\s+action|matter\s+(?:closed|resolved)|closed\s+without)\b",
    re.IGNORECASE,
)

_PRIVACY_EXEMPTION_RE = re.compile(
    r"\b(?:personal\s+privacy|privacy\s+interest|pers(?:onal)?\s+information|"
    r"right\s+to\s+privacy|privacy\s+exemption|6254\s*\(\s*c\s*\))\b",
    re.IGNORECASE,
)

_PUBLIC_CONTRACT_RE = re.compile(
    r"\b(?:public\s+contract|government\s+contract|publicly\s+funded|public\s+procurement|"
    r"public\s+bid|competitive\s+bid|public\s+expenditure|public\s+funds?)\b",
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
        "id": f"legal:l11:cpra_refusal_pattern:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l11_cpra_refusal_pattern",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A
# ---------------------------------------------------------------------------


def _check_alert_governance(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not _ALERT_REF_RE.search(text):
        return results

    if not _CORRECTIVE_ACTION_RE.search(text):
        results.append(
            _make_finding(
                "alert-governance-no-corrective-action",
                "Policy or governance alert referenced without documented corrective action "
                "(Schwartz Element 1: citizen complaint failure-to-investigate indicator)",
                "critical",
                {
                    "schwartz_element": 1,
                    "pattern_group": "A",
                    "detail": "Governance alerts referencing unresolved conduct issues without corrective action "
                    "or remediation documentation indicate a systemic failure to investigate citizen complaints; "
                    "see Schwartz, Monell's Untapped Potential, 125 Columbia L. Rev. 925 (2025)",
                },
            )
        )

    if not _TRAINING_RECORD_RE.search(text):
        results.append(
            _make_finding(
                "alert-governance-no-training-record",
                "Policy alert present but no corresponding training record or completion documentation found",
                "medium",
                {
                    "schwartz_element": 1,
                    "pattern_group": "A",
                    "detail": "Alerts without training follow-through indicate the corrective loop was not closed; "
                    "relevant to Monell failure-to-train theory",
                },
            )
        )

    if _CORRECTIVE_ACTION_RE.search(text) and not _TRAINING_RECORD_RE.search(text):
        results.append(
            _make_finding(
                "alert-governance-policy-no-implementation",
                "Policy alert with corrective action reference but no implementation or training record",
                "medium",
                {
                    "schwartz_element": 1,
                    "pattern_group": "A",
                    "detail": "Policy update without implementation evidence is a Monell 'deliberate indifference' marker",
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B
# ---------------------------------------------------------------------------


def _check_subpoena_insulation(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not _SUBPOENA_RE.search(text):
        return results

    if not _IA_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "subpoena-insulated-from-ia",
                "Subpoena or court-ordered production referenced without IA review or referral "
                "(structural analog to Magana subpoena-insulation directive)",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "B",
                    "detail": "Production of records under subpoena without IA coordination removes the internal "
                    "accountability mechanism Schwartz identifies as essential to Monell Element 1 complaint review",
                },
            )
        )

    if _BLANKET_ROUTING_RE.search(text) and not _IA_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "subpoena-blanket-routing-no-ia",
                "Subpoena production centralized through single supervisory channel without IA review",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "B",
                    "detail": "Centralized routing that bypasses IA is the structural signature of "
                    "complaint-suppression through administrative insulation",
                },
            )
        )

    if not _LEGAL_BASIS_RE.search(text):
        results.append(
            _make_finding(
                "subpoena-no-legal-basis-citation",
                "Subpoena compliance response does not cite legal authority for scope or redaction",
                "medium",
                {
                    "schwartz_element": 1,
                    "pattern_group": "B",
                    "detail": "Absence of statutory citation in subpoena-response documents prevents "
                    "reviewers from evaluating whether production scope was lawfully narrow",
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C
# ---------------------------------------------------------------------------


def _check_outside_counsel_posture(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    is_cpra = _CPRA_CONTEXT_RE.search(text)
    has_counsel = _OUTSIDE_COUNSEL_RE.search(text)

    if not (is_cpra and has_counsel):
        return results

    if not _DIRECT_RESPONSE_RE.search(text):
        results.append(
            _make_finding(
                "outside-counsel-cpra-deflection",
                "CPRA response routed through outside or retained counsel without records-custodian involvement "
                "(HP&B defensive posture indicator)",
                "medium",
                {
                    "schwartz_element": 1,
                    "pattern_group": "C",
                    "detail": "Interposing outside counsel between the requester and the records custodian "
                    "is a Schwartz-identified complaint-suppression mechanism that removes "
                    "transparency obligations from the operational layer",
                },
            )
        )

    results.append(
        _make_finding(
            "counsel-interposed-before-disclosure",
            "Attorney or outside counsel intermediary present in CPRA response chain without custodian confirmation",
            "medium",
            {
                "schwartz_element": 1,
                "pattern_group": "C",
                "detail": "Counsel-layer interposition as sole CPRA response mechanism is inconsistent "
                "with Gov. Code § 7922.000 direct-disclosure obligations",
            },
        )
    )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D
# ---------------------------------------------------------------------------


def _check_production_gap(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not _NO_RECORDS_RE.search(text):
        return results

    if _VENDOR_CONTRACT_RE.search(text):
        results.append(
            _make_finding(
                "no-responsive-records-vendor-contradiction",
                "Claim of no responsive records while document references vendor, contract, or procurement activity",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "D",
                    "detail": "Vendor or contract references in a document claiming no responsive records indicate "
                    "search scope was not commensurate with records known to exist; "
                    "consistent with Schwartz production-gap pattern under Monell Element 1",
                },
            )
        )

    if _PROGRAM_NAME_RE.search(text):
        results.append(
            _make_finding(
                "no-responsive-records-program-contradiction",
                "Claim of no responsive records while document references a named program or technology deployment",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "D",
                    "detail": "Program references alongside a no-records claim suggest willful scope narrowing "
                    "or failure to search operational records systems",
                },
            )
        )

    if _SCOPE_NARROWING_RE.search(text):
        results.append(
            _make_finding(
                "production-scope-unexplained-narrowing",
                "CPRA response acknowledges search-scope narrowing without citing statutory justification",
                "medium",
                {
                    "schwartz_element": 1,
                    "pattern_group": "D",
                    "detail": "Unilateral scope narrowing without exemption citation prevents the requester "
                    "from evaluating adequacy of search and forecloses appeal on the narrowed scope",
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E
# ---------------------------------------------------------------------------


def _check_pretextual_exemptions(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    if _PERSONNEL_EXEMPTION_RE.search(text) and _FINANCIAL_PROCUREMENT_RE.search(text):
        results.append(
            _make_finding(
                "personnel-exemption-non-personnel-records",
                "Peace officer personnel-file exemption (PC 832.7) invoked for records that appear to be "
                "financial, procurement, or administrative in character",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "E",
                    "statute": "Penal Code § 832.7",
                    "detail": "PC 832.7 covers personnel files and citizen complaints; applying it to "
                    "financial or procurement records is a facially pretextual exemption invocation "
                    "that suppresses accountability documentation",
                },
            )
        )

    if _DELIBERATIVE_EXEMPTION_RE.search(text) and _FINAL_DECISION_RE.search(text):
        results.append(
            _make_finding(
                "deliberative-process-post-decision-pretext",
                "Deliberative-process or attorney-client exemption invoked for records that reference "
                "a final decision, adopted policy, or public board action",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "E",
                    "detail": "Deliberative-process privilege does not attach to records that reflect a "
                    "final agency decision; invocation post-decision is a facially pretextual exemption; "
                    "see Gov. Code § 7922.000 balancing test",
                },
            )
        )

    if _LE_INVESTIGATION_EXEMPTION_RE.search(text) and _CASE_CLOSED_RE.search(text):
        results.append(
            _make_finding(
                "le-investigation-exemption-post-closure",
                "Law enforcement investigation exemption (Gov. Code § 7923.600 / 6254(f)) invoked after "
                "investigation has been closed or concluded",
                "high",
                {
                    "schwartz_element": 1,
                    "pattern_group": "E",
                    "statute": "Gov. Code § 7923.600",
                    "detail": "Investigation exemption does not survive case closure; "
                    "continued invocation after closure is a Schwartz Element 1 "
                    "complaint-suppression indicator -- the investigation ended, not the accountability obligation",
                },
            )
        )

    if _PRIVACY_EXEMPTION_RE.search(text) and _PUBLIC_CONTRACT_RE.search(text):
        results.append(
            _make_finding(
                "privacy-exemption-public-contract",
                "Personal-privacy exemption invoked for records that appear to concern public contracts "
                "or publicly funded expenditures",
                "medium",
                {
                    "schwartz_element": 1,
                    "pattern_group": "E",
                    "detail": "Public procurement and expenditure records carry a strong public interest "
                    "in disclosure that ordinarily overrides privacy interests under the "
                    "Gov. Code § 7922.000 balancing test; blanket privacy invocation without "
                    "balancing is facially pretextual",
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Run L-11 CPRA Refusal Pattern detection on a single document."""
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_alert_governance(text))
    findings.extend(_check_subpoena_insulation(text))
    findings.extend(_check_outside_counsel_posture(text))
    findings.extend(_check_production_gap(text))
    findings.extend(_check_pretextual_exemptions(text))

    return findings
