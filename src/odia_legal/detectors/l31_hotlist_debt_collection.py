"""L-31 Hotlist Debt Collection Pattern detector.

Detects the Ferguson-pattern misuse of ALPR infrastructure for revenue
generation and debt collection -- using surveillance technology designed
for public safety as a primary mechanism for identifying vehicles subject
to towing, booting, impound, or civil debt collection.

The Ferguson pattern (DOJ Ferguson Report 2015, Warren v. City of Chesapeake
(4th Cir. 2024)) holds that deploying public safety surveillance to maximize
revenue extraction from low-income residents converts police power into an
unconstitutional debt-collection mechanism violating the Fourth and Fourteenth
Amendments and 42 U.S.C. § 1983.

  A. Revenue-generation primary use              (rules 1-3)
     ALPR system described in terms of its revenue or fine-collection
     yield; towing, impound, or boot rates cited as primary metrics.

  B. Automated towing / debt enforcement trigger (rules 4-6)
     ALPR hit automatically triggers towing, booting, or impound
     without officer discretion or due-process interstitial step.

  C. Fee-schedule + ALPR linkage                 (rules 7-9)
     Fee schedule for impound, storage, or release directly tied to
     ALPR-triggered enforcement actions.

  D. Third-party collections integration         (rules 10-12)
     ALPR data shared with or used by debt collectors, collections
     agencies, or creditors for civil debt collection purposes.

  E. Policy-purpose mismatch                     (rules 13-15)
     Official use policy states public safety only but operational
     documents reveal revenue generation as a primary use.

Rule prefix: l31:hotlist-debt-{pattern}
Severity: critical -- automated towing without officer discretion;
                      ALPR-to-debt-collector data sharing;
                      revenue cited as primary operational metric
          high     -- fee schedule tied to ALPR hits; policy-purpose mismatch
          medium   -- revenue metrics cited alongside safety metrics without
                      proportionality analysis

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Revenue-generation primary use
# ---------------------------------------------------------------------------

_ALPR_DEPLOYMENT_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+(?:reader|recognition)|"
    r"license\s+plate\s+reader|LPR\s+(?:system|camera|network|deployment)|"
    r"plate\s+(?:reader|recognition|capture)\s+(?:system|camera)|"
    r"Flock\s+Safety|Flock\s+Group|Axon\s+(?:ALPR|LPR)|"
    r"Motorola\s+(?:ALPR|Vigilant)|license\s+plate\s+recognition)\b",
    re.IGNORECASE,
)

_REVENUE_METRIC_RE = re.compile(
    r"\b(?:revenue\s+(?:generated?|collected?|raised?|produced?|from\s+ALPR|from\s+LPR)|"
    r"fine\s+(?:revenue|collection\s+rate|yield)|"
    r"tow(?:ing)?\s+(?:revenue|yield|rate|count|per\s+(?:month|year|day))|"
    r"impound\s+(?:revenue|yield|rate|count|fee\s+collection)|"
    r"boot(?:ing)?\s+(?:revenue|count|rate|per\s+(?:month|year|day))|"
    r"collection\s+(?:rate|yield|efficiency)\s+(?:improved?|increased?|from\s+ALPR)|"
    r"recovered?\s+(?:\$[\d,]+|vehicles?|fines?)\s+(?:using|via|through|with)\s+(?:ALPR|LPR)|"
    r"cost.?effectiveness\s+(?:of\s+ALPR|measured\s+by\s+(?:tow|impound|fine)))\b",
    re.IGNORECASE,
)

_PUBLIC_SAFETY_FRAMING_RE = re.compile(
    r"\b(?:public\s+safety\s+(?:purpose|use|mission|objective)|"
    r"crime\s+(?:reduction|prevention|deterrence)|"
    r"officer\s+safety|stolen\s+vehicle\s+(?:recovery|detection)|"
    r"fugitive\s+(?:apprehension|identification|location)|"
    r"Amber\s+Alert|missing\s+(?:person|child))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: Automated towing / debt enforcement trigger
# ---------------------------------------------------------------------------

_AUTO_TOW_TRIGGER_RE = re.compile(
    r"\b(?:automatically?\s+(?:tow(?:ed)?|impound(?:ed)?|boot(?:ed)?|flagged?\s+for\s+tow)|"
    r"(?:ALPR|LPR)\s+hit\s+(?:triggers?|initiates?|results?\s+in|causes?)\s+(?:tow|impound|boot)|"
    r"(?:tow(?:ing)?|impound(?:ing)?|boot(?:ing)?)\s+(?:triggered?|initiated?|automated?|automatic)\s+by\s+(?:ALPR|LPR|hit)|"
    r"no\s+officer\s+(?:discretion|decision|contact|stop)\s+(?:required?|needed?|involved?)|"
    r"officer\s+(?:dispatched?\s+)?to\s+(?:tow|impound|boot)\s+(?:on\s+)?ALPR\s+hit|"
    r"fleet.?management\s+ALPR\s+(?:tow|boot|impound)\s+(?:program|system))\b",
    re.IGNORECASE,
)

_DUE_PROCESS_RE = re.compile(
    r"\b(?:officer\s+(?:discretion|review|verification|confirmation)|"
    r"verified?\s+(?:by\s+(?:an\s+)?officer|before\s+(?:tow|impound|boot))|"
    r"due\s+process\s+(?:review|notice|hearing)|"
    r"notice\s+(?:to|before)\s+(?:owner|registered\s+owner)\s+before\s+(?:tow|impound)|"
    r"opportunity\s+to\s+(?:contest|challenge|cure)\s+before\s+(?:tow|impound|boot))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Fee-schedule + ALPR linkage
# ---------------------------------------------------------------------------

_FEE_SCHEDULE_RE = re.compile(
    r"\b(?:tow(?:ing)?\s+fee|impound\s+fee|storage\s+fee|release\s+fee|"
    r"administrative\s+(?:fee|charge)\s+(?:for\s+)?(?:tow|impound|boot)|"
    r"daily\s+storage\s+(?:charge|fee|rate)|boot\s+(?:removal\s+)?fee|"
    r"redemption\s+fee|lien\s+(?:fee|sale)|"
    r"schedule\s+of\s+(?:fees?|fines?|charges?)\s+(?:for\s+)?(?:tow|impound|boot))\b",
    re.IGNORECASE,
)

_FEE_ALPR_NEXUS_RE = re.compile(
    r"\b(?:fees?\s+(?:collected?|generated?|from)\s+(?:ALPR|LPR|plate\s+reader)\s+(?:hits?|detections?)|"
    r"(?:ALPR|LPR)\s+(?:triggered?|initiated?)\s+(?:tow|impound|boot)\s+fees?|"
    r"revenue\s+from\s+(?:ALPR|LPR).(?:triggered?|initiated?|based)\s+(?:tow|impound|enforcement)|"
    r"(?:tow|impound|boot)\s+fees?\s+(?:tied\s+to|linked\s+to|based\s+on)\s+(?:ALPR|LPR)\s+(?:hit|detection|scan))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Third-party collections integration
# ---------------------------------------------------------------------------

_DEBT_COLLECTION_RE = re.compile(
    r"\b(?:debt\s+(?:collection|collector|collection\s+agency)|"
    r"collections?\s+agency|collections?\s+vendor|"
    r"civil\s+(?:debt|judgment)\s+(?:collection|enforcement)|"
    r"parking\s+(?:debt|fine\s+collection|ticket\s+collection)|"
    r"delinquent\s+(?:fine|fee|debt|obligation)|"
    r"unpaid\s+(?:fine|ticket|debt|obligation)\s+(?:collection|enforcement)|"
    r"municipal\s+debt\s+(?:collection|recovery))\b",
    re.IGNORECASE,
)

_DATA_SHARING_FOR_COLLECTIONS_RE = re.compile(
    r"\b(?:shared?\s+(?:ALPR|LPR|plate\s+reader)\s+(?:data|reads?)\s+with\s+(?:the\s+)?(?:debt|collections?|creditor)|"
    r"(?:ALPR|LPR|plate\s+reader)\s+(?:data|reads?)\s+(?:is\s+|are\s+)?shared?\s+with\s+(?:the\s+)?(?:debt|collections?|creditor)|"
    r"(?:debt|collections?|creditor)\s+(?:access(?:es?|ing)?|query(?:ing)?|uses?)\s+(?:ALPR|LPR)|"
    r"collections?\s+(?:company|agency|vendor)\s+(?:has\s+access\s+to|queries?|uses?)\s+(?:ALPR|LPR)|"
    r"third.party\s+(?:access|use)\s+(?:of\s+)?(?:ALPR|LPR)\s+(?:for\s+)?(?:debt|collections?|enforcement))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Policy-purpose mismatch
# ---------------------------------------------------------------------------

_POLICY_PUBLIC_SAFETY_ONLY_RE = re.compile(
    r"\b(?:ALPR\s+(?:is\s+)?used?\s+(?:only\s+for|solely\s+for|exclusively\s+for)\s+(?:public\s+safety|law\s+enforcement|criminal\s+investigation)|"
    r"(?:ALPR|LPR)\s+(?:data\s+)?(?:shall\s+not|may\s+not|must\s+not)\s+be\s+used?\s+for\s+(?:civil|commercial|revenue|debt|fine)\s+(?:enforcement|collection|purpose)|"
    r"prohibited?\s+(?:uses?|purposes?)\s+(?:include|are)\s+(?:revenue\s+generation|debt\s+collection|commercial\s+use))\b",
    re.IGNORECASE,
)

_OPERATIONAL_REVENUE_USE_RE = re.compile(
    r"\b(?:revenue\s+(?:targets?|goals?|quotas?|metrics?|objectives?)|"
    r"performance\s+(?:metric|indicator|target)\s+(?:based\s+on|measured\s+by)\s+(?:tow|impound|boot|revenue)|"
    r"increase(?:d|s)?\s+(?:tow(?:ing)?|impound|boot|fine)\s+(?:revenue|rate|volume)\s+(?:by|through|using)\s+(?:ALPR|LPR)|"
    r"maximiz(?:e|ing)\s+(?:tow(?:ing)?|impound|revenue|fine\s+collection)\s+(?:through|via|using|with)\s+(?:ALPR|LPR))\b",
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
        "id": f"legal:l31:hotlist_debt:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l31_hotlist_debt_collection",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Revenue-generation primary use
# ---------------------------------------------------------------------------


def _check_revenue_primary_use(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_revenue = bool(_REVENUE_METRIC_RE.search(text))

    if not (has_alpr and has_revenue):
        return results

    if not _PUBLIC_SAFETY_FRAMING_RE.search(text):
        results.append(
            _make_finding(
                "alpr-revenue-primary-no-safety-framing",
                "ALPR deployment described in terms of revenue, tow, or fine yield metrics "
                "without public safety framing -- Ferguson-pattern revenue-extraction use",
                "critical",
                {
                    "governance_layer": "revenue_primary_use",
                    "pattern_group": "A",
                    "legal_theory": "Ferguson pattern (DOJ 2015); 42 U.S.C. § 1983",
                    "detail": (
                        "When an ALPR deployment is described primarily by its revenue yield, "
                        "tow rate, or fine collection efficiency without public safety framing, "
                        "the document reveals that revenue extraction is the operational purpose; "
                        "the Ferguson DOJ Report (2015) and Warren v. City of Chesapeake (4th Cir. "
                        "2024) hold that deploying police power primarily to generate revenue from "
                        "low-income residents converts surveillance into an unconstitutional "
                        "debt-collection mechanism"
                    ),
                },
            )
        )
    else:
        results.append(
            _make_finding(
                "alpr-revenue-metric-with-safety-framing",
                "ALPR deployment documents both revenue metrics and public safety framing -- "
                "dual-use concern requiring proportionality analysis",
                "medium",
                {
                    "governance_layer": "revenue_primary_use",
                    "pattern_group": "A",
                    "legal_theory": "Ferguson pattern (DOJ 2015)",
                    "detail": (
                        "An ALPR deployment that documents both revenue/enforcement metrics "
                        "and public safety objectives requires proportionality analysis to "
                        "determine whether the revenue-generation function has become the "
                        "operational primary use; the Ferguson pattern can manifest even when "
                        "public safety language is present if enforcement patterns reveal "
                        "revenue prioritization"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: Automated towing / debt enforcement trigger
# ---------------------------------------------------------------------------


def _check_auto_tow_trigger(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_auto_tow = bool(_AUTO_TOW_TRIGGER_RE.search(text))

    if not (has_alpr and has_auto_tow):
        return results

    if not _DUE_PROCESS_RE.search(text):
        results.append(
            _make_finding(
                "auto-tow-no-officer-discretion-no-due-process",
                "ALPR hit automatically triggers towing or impound without documented officer "
                "discretion review or due-process interstitial step",
                "critical",
                {
                    "governance_layer": "automated_enforcement",
                    "pattern_group": "B",
                    "legal_theory": "Fourteenth Amendment; 42 U.S.C. § 1983; Ferguson pattern",
                    "detail": (
                        "Automated towing triggered by ALPR hit without officer discretion "
                        "or a pre-deprivation opportunity to contest removes the human judgment "
                        "layer that the Fourteenth Amendment's due process requirement demands "
                        "before a property deprivation; the automation of towing decisions also "
                        "amplifies disparate impact on low-income vehicle owners who cannot "
                        "immediately pay redemption fees, converting automated enforcement into "
                        "automated wealth-based detention of property"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Fee-schedule + ALPR linkage
# ---------------------------------------------------------------------------


def _check_fee_schedule_alpr_linkage(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_fee = bool(_FEE_SCHEDULE_RE.search(text))

    if not (has_alpr and has_fee):
        return results

    if _FEE_ALPR_NEXUS_RE.search(text):
        results.append(
            _make_finding(
                "fee-schedule-tied-to-alpr-hits",
                "Fee schedule for towing, impound, or boot directly linked to ALPR hit "
                "revenue -- monetized enforcement trigger",
                "high",
                {
                    "governance_layer": "fee_schedule",
                    "pattern_group": "C",
                    "legal_theory": "Ferguson pattern; Equal Protection (14th Amend.)",
                    "detail": (
                        "A fee schedule that explicitly links revenue to ALPR-triggered "
                        "enforcement actions documents the financial incentive structure "
                        "that drives the Ferguson pattern; each ALPR hit becomes a revenue "
                        "event, creating organizational pressure to maximize hits rather than "
                        "to exercise enforcement discretion in the public interest"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Third-party collections integration
# ---------------------------------------------------------------------------


def _check_third_party_collections(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_debt = bool(_DEBT_COLLECTION_RE.search(text))

    if not (has_alpr and has_debt):
        return results

    if _DATA_SHARING_FOR_COLLECTIONS_RE.search(text):
        results.append(
            _make_finding(
                "alpr-data-shared-with-debt-collectors",
                "ALPR data shared with or accessible to debt collectors or collections "
                "agencies -- surveillance infrastructure repurposed for civil debt enforcement",
                "critical",
                {
                    "governance_layer": "third_party_collections",
                    "pattern_group": "D",
                    "statute": "Civil Code 1798.90.51 (SB 34); 42 U.S.C. § 1983",
                    "detail": (
                        "Sharing ALPR data with private debt collectors converts public "
                        "surveillance infrastructure into a civil debt enforcement tool; "
                        "Civil Code 1798.90.51 limits ALPR data use to law enforcement and "
                        "public safety purposes and does not authorize sharing with private "
                        "collectors; this use also raises Fourth Amendment concerns under "
                        "Carpenter v. United States (2018) for the aggregation of location "
                        "data to serve private financial interests"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Policy-purpose mismatch
# ---------------------------------------------------------------------------


def _check_policy_purpose_mismatch(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_policy_safety_only = bool(_POLICY_PUBLIC_SAFETY_ONLY_RE.search(text))
    has_operational_revenue = bool(_OPERATIONAL_REVENUE_USE_RE.search(text))

    if not has_alpr:
        return results

    if has_policy_safety_only and has_operational_revenue:
        results.append(
            _make_finding(
                "policy-safety-only-operational-revenue-use",
                "ALPR usage policy states public-safety-only purpose but operational "
                "documents reveal revenue-generation targets -- policy-practice mismatch",
                "high",
                {
                    "governance_layer": "policy_mismatch",
                    "pattern_group": "E",
                    "legal_theory": "Ferguson pattern; 42 U.S.C. § 1983",
                    "detail": (
                        "A usage policy that declares public-safety-only ALPR use while "
                        "operational documents set revenue targets or measure performance "
                        "by tow/impound/fine yield reveals a governance gap between the "
                        "nominal policy and actual operational priorities; this mismatch "
                        "supports a Ferguson-pattern claim that the public safety framing "
                        "is pretextual and that revenue extraction is the operational purpose"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Detect Ferguson-pattern hotlist debt collection misuse in a public agency document.

    Args:
        doc: Document dict with text in 'text', 'content', 'body', or 'raw_text'.

    Returns:
        List of anomaly findings; empty list if no debt collection patterns detected.
    """
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_revenue_primary_use(text))
    findings.extend(_check_auto_tow_trigger(text))
    findings.extend(_check_fee_schedule_alpr_linkage(text))
    findings.extend(_check_third_party_collections(text))
    findings.extend(_check_policy_purpose_mismatch(text))
    return findings
