"""L-28 Vendor Substitution Pattern detector.

Detects the governance gap created when a surveillance vendor is cancelled and
replaced by a different vendor whose technology preserves the identical capability.
The operative legal theory (Bartholomew v. Parking Concepts, 118 Cal.App.5th 813
(2026); Civil Code 1798.90.54) holds that statutory-tort liability attaches to the
capability, not the vendor -- so vendor substitution without governance renewal
creates a remediation illusion while the underlying constitutional exposure continues.

Confirmed pattern (Nov 2026): Flock Safety cancelled in four jurisdictions
(Syracuse, Denver, Reno, Fresno), each replaced by Axon ALPR with capability preserved.

  A. Cancellation plus capability preservation   (rules 1-3)
     Vendor cancellation or non-renewal immediately followed by contract award
     to a replacement vendor providing equivalent surveillance capability.

  B. Governance gap at substitution              (rules 4-6)
     Usage policy, retention schedule, or audit-log obligation not updated
     to name the replacement vendor at the time of substitution.

  C. Dollar escalation without policy review     (rules 7-9)
     Replacement contract substantially larger than cancelled contract without
     a governance review proportional to the expanded capability or expenditure.

  D. Cross-jurisdiction substitution signal      (rules 10-12)
     Document reflects awareness of the substitution pattern across multiple
     jurisdictions without independent local governance analysis.

  E. Capability-based remedy gap                 (rules 13-15)
     Existing court order, settlement, or policy obligation names the cancelled
     vendor rather than the capability; substitution may void the obligation.

Rule prefix: l28:vendor-substitution-{pattern}
Severity: critical -- capability preserved + governance not updated after substitution;
                      remedy/obligation names cancelled vendor while capability continues
          high     -- governance gap at substitution; dollar escalation without review
          medium   -- cross-jurisdiction signal without local analysis;
                      substitution with no notice to oversight body

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Cancellation plus capability preservation
# ---------------------------------------------------------------------------

_VENDOR_CANCEL_RE = re.compile(
    r"\b(?:cancel(?:l(?:ed|ing|ation))?|non.?renew(?:al|ing|ed)?|"
    r"terminat(?:e(?:d)?|ing|ion)(?:\s+(?:the\s+)?(?:contract|agreement|MSA))?|"
    r"not\s+(?:renew(?:ing)?|extend(?:ing)?)\s+(?:the\s+)?(?:contract|agreement)|"
    r"end(?:ed|ing)?\s+(?:the\s+)?(?:contract|agreement|relationship)|"
    r"discontinu(?:e(?:d)?|ing|ation)\s+(?:of\s+)?(?:the\s+)?(?:contract|service|vendor))\b",
    re.IGNORECASE,
)

_FLOCK_RE = re.compile(
    r"\b(?:Flock\s+Safety|Flock\s+Group|Flock\s+ALPR|Flock\s+camera)\b",
    re.IGNORECASE,
)

_AXON_RE = re.compile(
    r"\b(?:Axon\s+Enterprise|Axon\s+ALPR|Axon\s+camera|Axon\s+(?:license\s+plate|LPR))\b",
    re.IGNORECASE,
)

_MOTOROLA_RE = re.compile(
    r"\b(?:Motorola\s+Solutions|Motorola\s+ALPR|Vigilant\s+Solutions|"
    r"LEARN\s+(?:system|network)|Motorola\s+(?:license\s+plate|LPR))\b",
    re.IGNORECASE,
)

_ALPR_CAPABILITY_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+(?:reader|recognition)|"
    r"license\s+plate\s+reader|LPR\s+(?:system|camera|network|deployment)|"
    r"plate\s+(?:reader|recognition|capture)\s+(?:system|network|camera)|"
    r"fixed\s+(?:camera|ALPR|LPR)|mobile\s+(?:ALPR|LPR|plate\s+reader))\b",
    re.IGNORECASE,
)

_REPLACEMENT_AWARD_RE = re.compile(
    r"\b(?:award(?:ed|ing)?\s+(?:\w+\s+){0,5}(?:contract|agreement|MSA)\s+(?:to|with)|"
    r"award(?:ed|ing)?\s+to\s|"
    r"(?:ALPR|LPR|license\s+plate\s+reader|surveillance|camera)\s+(?:contract\s+)?award(?:ed)?|"
    r"(?:new|replacement)\s+(?:\w+\s+){0,3}award(?:ed)?|"
    r"approved?\s+(?:\w+\s+){0,4}(?:contract|MSA|agreement)\s+(?:to|with)|"
    r"selected?\s+(?:as\s+)?(?:(?:new|replacement)\s+)?(?:vendor|provider|system|replacement)\b|"
    r"replac(?:e(?:d)?|ing|ement)\s+(?:with|vendor)|"
    r"transition(?:ed|ing)?\s+to|migrat(?:ed|ing)?\s+to|switch(?:ed|ing)?\s+to)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: Governance gap at substitution
# ---------------------------------------------------------------------------

_USAGE_POLICY_RE = re.compile(
    r"\b(?:usage\s+policy|use\s+policy|ALPR\s+policy|"
    r"surveillance\s+(?:use\s+)?policy|data\s+retention\s+(?:policy|schedule)|"
    r"retention\s+(?:policy|schedule|period)|audit\s+log\s+(?:policy|requirement)|"
    r"access\s+(?:policy|log\s+policy|control\s+policy))\b",
    re.IGNORECASE,
)

_POLICY_UPDATE_RE = re.compile(
    r"\b(?:policy\s+(?:was\s+)?(?:updated?|revised?|amended?|modified?)\s+to\s+(?:reflect|name|include)|"
    r"(?:updated?|revised?|amended?)\s+(?:the\s+)?(?:\w+\s+){0,5}policy\s+to\s+(?:name|reflect|include|cover)|"
    r"policy\s+amendment\s+(?:to\s+)?(?:reflect|cover|include)\s+(?:the\s+)?(?:new|replacement|Axon|Motorola))\b",
    re.IGNORECASE,
)

_VENDOR_NAMED_IN_POLICY_RE = re.compile(
    r"\b(?:policy\s+(?:names?|identifies?|specifies?|references?)\s+(?:Axon|Flock|Motorola|vendor)|"
    r"(?:Axon|Flock|Motorola)\s+(?:is\s+)?(?:named?|identified?|specified?)\s+in\s+(?:the\s+)?policy|"
    r"vendor.?specific\s+policy|policy\s+updated?\s+for\s+(?:Axon|Flock|Motorola))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Dollar escalation without policy review
# ---------------------------------------------------------------------------

_LARGE_CONTRACT_RE = re.compile(
    r"\$\s*(?:[5-9]\d{2},\d{3}|\d{1,3}(?:,\d{3}){2,})|"
    r"\b(?:[5-9]\d{2})\s*thousand\b|\b(?:\d+)\s*million\b",
    re.IGNORECASE,
)

_ESCALATION_RE = re.compile(
    r"\b(?:larger?\s+contract|greater\s+(?:value|amount|cost)|"
    r"increase(?:d|s)?\s+(?:from|over)\s+(?:the\s+)?(?:prior|previous|original|former)|"
    r"(?:substantially|significantly)\s+(?:larger?|more\s+expensive|higher)|"
    r"expanded\s+(?:contract|deployment|coverage|scope)|"
    r"additional\s+cameras?|more\s+cameras?|expanded\s+camera\s+(?:network|coverage))\b",
    re.IGNORECASE,
)

_GOVERNANCE_REVIEW_RE = re.compile(
    r"\b(?:governance\s+review|policy\s+review|council\s+(?:review|deliberation)|"
    r"independent\s+(?:review|audit|assessment)|"
    r"proportional\s+(?:oversight|review|scrutiny)|"
    r"expanded\s+(?:oversight|review)\s+(?:for|proportional))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Cross-jurisdiction substitution signal
# ---------------------------------------------------------------------------

_MULTI_JURISDICTION_RE = re.compile(
    r"\b(?:other\s+(?:cities|municipalities|agencies|jurisdictions|departments)\s+(?:have|are|also)|"
    r"(?:similar|same|identical)\s+(?:substitution|transition|switch|migration|pattern)\s+(?:in|as\s+in|occurred\s+in)|"
    r"across\s+(?:multiple|several|other)\s+(?:jurisdictions|cities|municipalities)|"
    r"national\s+(?:trend|pattern|wave)|"
    r"(?:Syracuse|Denver|Reno|Fresno)\s+(?:also|similarly|likewise)|"
    r"(?:in\s+)?(?:Syracuse|Denver|Reno|Fresno)(?:\s+and\s+(?:Syracuse|Denver|Reno|Fresno))+)\b",
    re.IGNORECASE,
)

_LOCAL_GOVERNANCE_ANALYSIS_RE = re.compile(
    r"\b(?:local\s+(?:analysis|review|assessment|impact\s+study)|"
    r"independent\s+(?:local|community|city|county)\s+(?:analysis|review|assessment)|"
    r"local\s+(?:community|stakeholder)\s+(?:input|engagement|review)|"
    r"jurisdiction.?specific\s+(?:review|analysis|assessment))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Capability-based remedy gap
# ---------------------------------------------------------------------------

_COURT_ORDER_RE = re.compile(
    r"\b(?:consent\s+decree|court\s+order|injunction|settlement\s+agreement|"
    r"preliminary\s+injunction|permanent\s+injunction|"
    r"remediation\s+order|corrective\s+action\s+order|"
    r"stipulated\s+judgment|entered\s+judgment)\b",
    re.IGNORECASE,
)

_VENDOR_SPECIFIC_OBLIGATION_RE = re.compile(
    r"\b(?:Flock\s+Safety\s+(?:must|shall|is\s+required|agrees?\s+to)|"
    r"(?:the\s+)?(?:Flock(?:\s+Safety)?|vendor)\s+(?:contract|agreement|MSA)\s+(?:requires?|mandates?|obligates?)|"
    r"obligation\s+applies?\s+to\s+Flock|Flock.?specific\s+(?:obligation|requirement|restriction)|"
    r"Flock\s+shall\s+(?:not|cease|discontinue|provide))\b",
    re.IGNORECASE,
)

_CAPABILITY_BASED_REMEDY_RE = re.compile(
    r"\b(?:regardless\s+of\s+vendor|attaches?\s+to\s+(?:the\s+)?capability|"
    r"governs?\s+(?:the\s+)?(?:capability|technology|system)\s+(?:regardless|irrespective)|"
    r"applies?\s+to\s+(?:any|all)\s+(?:ALPR|license\s+plate\s+reader|surveillance)\s+(?:vendor|system)|"
    r"vendor.?neutral|technology.?neutral\s+(?:policy|obligation|remedy))\b",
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
        "id": f"legal:l28:vendor_substitution:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l28_vendor_substitution",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Cancellation plus capability preservation
# ---------------------------------------------------------------------------


def _check_cancellation_capability_preserved(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_cancel = bool(_VENDOR_CANCEL_RE.search(text))
    has_alpr_capability = bool(_ALPR_CAPABILITY_RE.search(text))
    has_flock = bool(_FLOCK_RE.search(text))
    has_axon = bool(_AXON_RE.search(text))
    has_motorola = bool(_MOTOROLA_RE.search(text))
    has_replacement = bool(_REPLACEMENT_AWARD_RE.search(text))

    flock_to_axon = has_flock and has_cancel and has_axon and has_replacement
    flock_to_motorola = has_flock and has_cancel and has_motorola and has_replacement
    generic_substitution = has_cancel and has_alpr_capability and has_replacement

    if flock_to_axon:
        results.append(
            _make_finding(
                "flock-to-axon-alpr-capability-preserved",
                "Flock Safety ALPR contract cancelled and replaced by Axon ALPR -- "
                "capability preserved, confirmed substitution pattern (Bartholomew v. Parking Concepts)",
                "critical",
                {
                    "governance_layer": "capability_substitution",
                    "pattern_group": "A",
                    "statute": "Civil Code 1798.90.54 (Bartholomew)",
                    "detail": (
                        "Bartholomew v. Parking Concepts, 118 Cal.App.5th 813 (2026) holds that "
                        "ALPR statutory-tort liability under Civil Code 1798.90.54 attaches to "
                        "the capability (automated license plate reading and queryable database) "
                        "rather than to the specific vendor; cancelling Flock Safety and deploying "
                        "Axon ALPR preserves the identical constitutional exposure under Chatrie v. "
                        "United States (2026) and the In re Flock Group litigation -- the vendor "
                        "substitution without governance renewal creates a remediation illusion"
                    ),
                },
            )
        )

    elif flock_to_motorola:
        results.append(
            _make_finding(
                "flock-to-motorola-alpr-capability-preserved",
                "Flock Safety ALPR contract cancelled and replaced by Motorola/Vigilant ALPR -- "
                "capability preserved, liability attaches to capability not vendor",
                "critical",
                {
                    "governance_layer": "capability_substitution",
                    "pattern_group": "A",
                    "statute": "Civil Code 1798.90.54 (Bartholomew)",
                    "detail": (
                        "Motorola/Vigilant ALPR substitution for Flock Safety preserves the ALPR "
                        "capability and all associated constitutional exposure under Chatrie (2026) "
                        "and Civil Code 1798.90.54; the confirmed four-jurisdiction substitution "
                        "pattern (Syracuse, Denver, Reno, Fresno) demonstrates that capability "
                        "governance must be vendor-neutral to provide meaningful protection"
                    ),
                },
            )
        )

    elif generic_substitution and not (flock_to_axon or flock_to_motorola):
        results.append(
            _make_finding(
                "alpr-vendor-substitution-capability-preserved",
                "ALPR vendor substitution with capability preserved -- governance obligations "
                "must attach to capability, not cancelled vendor",
                "high",
                {
                    "governance_layer": "capability_substitution",
                    "pattern_group": "A",
                    "statute": "Civil Code 1798.90.54 (Bartholomew)",
                    "detail": (
                        "ALPR vendor substitution that preserves the license-plate-reading and "
                        "queryable-database capability requires governance renewal proportional to "
                        "the original deployment; a cancellation-and-substitution without updating "
                        "usage policy, retention schedule, and audit-log obligations perpetuates "
                        "the constitutional exposure under Civil Code 1798.90.54"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: Governance gap at substitution
# ---------------------------------------------------------------------------


def _check_governance_gap(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_cancel = bool(_VENDOR_CANCEL_RE.search(text))
    has_alpr = bool(_ALPR_CAPABILITY_RE.search(text))
    has_replacement = bool(_REPLACEMENT_AWARD_RE.search(text))

    if not (has_cancel and has_replacement and has_alpr):
        return results

    if _USAGE_POLICY_RE.search(text) and not _POLICY_UPDATE_RE.search(text):
        results.append(
            _make_finding(
                "usage-policy-not-updated-at-substitution",
                "ALPR usage policy referenced but not updated to name replacement vendor "
                "at time of vendor substitution",
                "critical",
                {
                    "governance_layer": "governance_gap",
                    "pattern_group": "B",
                    "statute": "Civil Code 1798.90.51 (SB 34)",
                    "detail": (
                        "Civil Code 1798.90.51 requires ALPR operators to maintain and implement "
                        "a usage policy naming the system in use; a substitution that preserves "
                        "the capability without updating the policy to name the replacement vendor "
                        "violates the usage-policy requirement and signals that the agency treated "
                        "the substitution as administratively invisible"
                    ),
                },
            )
        )

    if not _USAGE_POLICY_RE.search(text):
        results.append(
            _make_finding(
                "no-usage-policy-at-substitution",
                "ALPR vendor substitution with no usage policy referenced -- governance frame "
                "entirely absent at capability transition point",
                "high",
                {
                    "governance_layer": "governance_gap",
                    "pattern_group": "B",
                    "statute": "Civil Code 1798.90.51 (SB 34)",
                    "detail": (
                        "An ALPR vendor substitution that proceeds without any usage policy "
                        "reference is the maximum governance gap scenario: the agency is "
                        "transitioning surveillance capability between vendors without the "
                        "governance framework that Civil Code 1798.90.51 requires, leaving "
                        "the deployment legally unmoored at the moment of highest change risk"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Dollar escalation without policy review
# ---------------------------------------------------------------------------


def _check_dollar_escalation(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_cancel = bool(_VENDOR_CANCEL_RE.search(text))
    has_replacement = bool(_REPLACEMENT_AWARD_RE.search(text))
    has_alpr = bool(_ALPR_CAPABILITY_RE.search(text))

    if not (has_cancel and has_replacement and has_alpr):
        return results

    if _LARGE_CONTRACT_RE.search(text) and _ESCALATION_RE.search(text):
        if not _GOVERNANCE_REVIEW_RE.search(text):
            results.append(
                _make_finding(
                    "escalated-contract-no-governance-review",
                    "ALPR vendor substitution with substantially larger replacement contract "
                    "without proportional governance review",
                    "high",
                    {
                        "governance_layer": "dollar_escalation",
                        "pattern_group": "C",
                        "detail": (
                            "A vendor substitution that escalates the total contract value -- "
                            "expanded camera network, longer term, higher per-unit cost -- without "
                            "proportional governance review signals that the expanded capability "
                            "deployment is proceeding without the oversight mechanisms that larger "
                            "surveillance expenditures require; the confirmed substitution pattern "
                            "shows Reno's replacement contract ($21.8M Axon) dwarfed its Flock "
                            "contract, while governance processes were unchanged"
                        ),
                    },
                )
            )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Cross-jurisdiction substitution signal
# ---------------------------------------------------------------------------


def _check_cross_jurisdiction_signal(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_CAPABILITY_RE.search(text))

    if not has_alpr:
        return results

    if _MULTI_JURISDICTION_RE.search(text) and not _LOCAL_GOVERNANCE_ANALYSIS_RE.search(
        text
    ):
        results.append(
            _make_finding(
                "multi-jurisdiction-pattern-no-local-analysis",
                "Document reflects awareness of cross-jurisdiction substitution pattern without "
                "independent local governance analysis",
                "medium",
                {
                    "governance_layer": "cross_jurisdiction",
                    "pattern_group": "D",
                    "detail": (
                        "Awareness that other jurisdictions have made the same vendor substitution "
                        "without an independent local governance analysis suggests the agency "
                        "is tracking the national pattern but has not evaluated its own governance "
                        "obligations independently; the confirmed four-jurisdiction pattern "
                        "(Syracuse, Denver, Reno, Fresno) demonstrates that the substitution "
                        "wave is a known phenomenon requiring proactive governance response"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Capability-based remedy gap
# ---------------------------------------------------------------------------


def _check_remedy_gap(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_cancel = bool(_VENDOR_CANCEL_RE.search(text))
    has_alpr = bool(_ALPR_CAPABILITY_RE.search(text))

    if not (has_cancel and has_alpr):
        return results

    if _COURT_ORDER_RE.search(text) and _VENDOR_SPECIFIC_OBLIGATION_RE.search(text):
        if not _CAPABILITY_BASED_REMEDY_RE.search(text):
            results.append(
                _make_finding(
                    "court-order-vendor-specific-not-capability-based",
                    "Court order or settlement obligation names cancelled vendor -- substitution "
                    "may void the obligation while capability continues (remedy gap)",
                    "critical",
                    {
                        "governance_layer": "remedy_gap",
                        "pattern_group": "E",
                        "statute": "Civil Code 1798.90.54 (Bartholomew)",
                        "detail": (
                            "A court order or settlement agreement naming a specific vendor (Flock "
                            "Safety) rather than the underlying capability (ALPR deployment) may "
                            "become unenforceable upon vendor substitution; Bartholomew v. Parking "
                            "Concepts confirms that liability attaches to the capability, so a "
                            "vendor-specific remedy that does not follow capability creates a gap "
                            "between the nominal compliance (vendor cancelled) and the continuing "
                            "constitutional exposure (ALPR capability preserved)"
                        ),
                    },
                )
            )

    if _VENDOR_SPECIFIC_OBLIGATION_RE.search(
        text
    ) and not _CAPABILITY_BASED_REMEDY_RE.search(text):
        if not _COURT_ORDER_RE.search(text):
            results.append(
                _make_finding(
                    "policy-obligation-vendor-specific-not-capability-based",
                    "Policy obligation names cancelled vendor rather than capability -- "
                    "substitution may render the obligation inoperative",
                    "high",
                    {
                        "governance_layer": "remedy_gap",
                        "pattern_group": "E",
                        "detail": (
                            "A policy obligation that names a specific vendor rather than the "
                            "capability becomes inoperative upon vendor substitution; the confirmed "
                            "four-jurisdiction substitution pattern demonstrates that vendor-specific "
                            "obligations are systematically evaded through vendor cycling; the "
                            "remedy must name the capability (ALPR deployment) to survive "
                            "the substitution cycle"
                        ),
                    },
                )
            )

    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Detect vendor substitution governance gap patterns in a public agency document.

    Args:
        doc: Document dict with text in 'text', 'content', 'body', or 'raw_text'.

    Returns:
        List of anomaly findings; empty list if no substitution patterns detected.
    """
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_cancellation_capability_preserved(text))
    findings.extend(_check_governance_gap(text))
    findings.extend(_check_dollar_escalation(text))
    findings.extend(_check_cross_jurisdiction_signal(text))
    findings.extend(_check_remedy_gap(text))
    return findings
