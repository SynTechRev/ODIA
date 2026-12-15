"""L-32 Pretrial Ability-to-Pay Omission detector.

Detects failure to conduct or document an ability-to-pay (ATP) inquiry
before imposing pretrial conditions that operate as de facto detention
through wealth-based incapacity, as required by In re Humphrey (Cal. 2021),
8 Cal.5th 1024, and the Fourteenth Amendment's equal protection and
due process requirements.

The Humphrey doctrine holds that a court may not impose a money bail
amount that the defendant cannot afford; doing so, without an individualized
ATP inquiry and documented findings, is unconstitutional wealth-based
detention that must be treated as a detention order subject to strict
scrutiny. The doctrine extends to any pretrial release condition whose
practical effect is to detain an indigent person while releasing a
similarly situated wealthy person.

Where ALPR infrastructure contributes to the arrest-to-bail pipeline --
e.g., a Flock hotlist hit that triggers an arrest and subsequently a
bail-or-jail decision -- the absence of ATP documentation in agency
records is a Humphrey violation the ALPR deployment makes systematically
more likely to occur at scale.

  A. No ATP inquiry documented                   (rules 1-3)
     Bail or secured release condition set without documented ATP finding.

  B. ATP boilerplate / rubber-stamp              (rules 4-6)
     ATP inquiry present but non-individualized; uses a uniform amount
     regardless of individual financial circumstances.

  C. Pretrial detention through alternative conditions  (rules 7-9)
     Non-monetary condition (electronic monitoring fee, check-in fee,
     supervision fee) imposed without ATP assessment.

  D. ALPR-to-bail pipeline without ATP safeguard (rules 10-12)
     Automated ALPR hit triggers arrest and custody without downstream
     ATP documentation in agency protocols.

  E. Policy silence on Humphrey compliance       (rules 13-15)
     Agency policy documents do not reference Humphrey or ability-to-pay
     requirements despite operating a detention or release decision process.

Rule prefix: l32:pretrial-atp-{pattern}
Severity: critical -- bail set without any ATP inquiry;
                      ALPR-to-custody pipeline with no ATP safeguard;
                      electronic monitoring fee without ATP
          high     -- ATP boilerplate / rubber-stamp findings;
                      policy silence on Humphrey where ATP decisions are made
          medium   -- policy references Humphrey but lacks implementation detail

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: No ATP inquiry documented
# ---------------------------------------------------------------------------

_BAIL_CUSTODY_RE = re.compile(
    r"\b(?:bail\s+(?:set|amount|schedule|hearing|bond)|"
    r"cash\s+bail|bail\s+and\s+release|pretrial\s+(?:detention|release|custody)|"
    r"release\s+on\s+(?:bail|bond|own\s+recognizance|OR\s+release)|"
    r"secured\s+(?:release|bond|bail)|"
    r"money\s+(?:bail|bond)|"
    r"held\s+(?:in\s+lieu\s+of|on)\s+bail|"
    r"booked\s+and\s+(?:held|detained)|"
    r"custody\s+(?:in\s+lieu\s+of|pending)\s+bail|"
    r"pretrial\s+services?\s+(?:report|assessment|recommendation))\b",
    re.IGNORECASE,
)

_ATP_DOCUMENTED_RE = re.compile(
    r"\b(?:ability.to.pay|financial\s+(?:assessment|evaluation|inquiry|circumstances|resources)|"
    r"indigenc(?:y|e|t)\s+(?:finding|determination|inquiry|assessment)|"
    r"means\s+(?:test|assessment)|"
    r"ability\s+to\s+(?:pay|afford|post)\s+(?:bail|bond)|"
    r"financial\s+hardship|"
    r"cannot\s+(?:afford|pay|post)\s+(?:bail|bond)|"
    r"Humphrey\s+(?:finding|inquiry|standard|compliance)|"
    r"8\s*Cal\.?\s*5th\s*1024|"
    r"In\s+re\s+Humphrey)\b",
    re.IGNORECASE,
)

_BAIL_AMOUNT_SET_RE = re.compile(
    r"\b(?:bail\s+(?:was\s+)?(?:set\s+at|fixed\s+at|amount\s+of)\s*\$[\d,]+|"
    r"bail\s+is\s+\$[\d,]+|"
    r"\$[\d,]+\s+bail|"
    r"bail\s+schedule|"
    r"standard\s+bail|"
    r"schedule\s+bail\s+amount)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: ATP boilerplate / rubber-stamp
# ---------------------------------------------------------------------------

_BOILERPLATE_ATP_RE = re.compile(
    r"\b(?:standard\s+(?:bail\s+amount|schedule\s+amount)\s+(?:is|was|shall\s+be)\s+applied|"
    r"bail\s+(?:set\s+)?per\s+(?:schedule|schedule\s+amount|standard|county\s+schedule)|"
    r"schedule\s+bail\s+(?:applies?|shall\s+apply|governs?)|"
    r"no\s+individual(?:ized)?\s+(?:financial|ATP|ability.to.pay)\s+(?:inquiry|assessment|finding)|"
    r"financial\s+circumstances?\s+not\s+(?:documented|assessed|considered|evaluated))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Pretrial detention through alternative conditions
# ---------------------------------------------------------------------------

_ELECTRONIC_MONITORING_FEE_RE = re.compile(
    r"\b(?:electronic\s+(?:monitoring|surveillance)\s+(?:fee|cost|charge|program\s+fee)|"
    r"GPS\s+monitoring\s+(?:fee|cost|charge)|"
    r"ankle\s+(?:monitor|bracelet)\s+(?:fee|cost|rental\s+fee|daily\s+fee)|"
    r"check.in\s+(?:fee|cost|charge)|"
    r"supervision\s+(?:fee|cost|charge)\s+(?:for\s+pretrial|as\s+condition)|"
    r"home\s+detention\s+(?:fee|cost|charge)|"
    r"pretrial\s+(?:program|supervision)\s+(?:fee|cost|charge))\b",
    re.IGNORECASE,
)

_FEE_ATP_RE = re.compile(
    r"\b(?:fee\s+(?:waiver|reduction|exemption)\s+(?:for\s+)?(?:indigent|low.income|financial\s+hardship)|"
    r"ability.to.pay\s+(?:determination|inquiry|finding)\s+(?:for\s+)?(?:monitoring|supervision|program)\s+fee|"
    r"financial\s+assessment\s+(?:required|conducted?|completed?)\s+(?:before|prior\s+to)\s+(?:fee|monitoring|supervision)|"
    r"fee\s+waived?\s+(?:based\s+on|due\s+to)\s+(?:financial|indigenc|inability\s+to\s+pay))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: ALPR-to-bail pipeline without ATP safeguard
# ---------------------------------------------------------------------------

_ALPR_DEPLOYMENT_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+(?:reader|recognition)|"
    r"license\s+plate\s+reader|LPR\s+(?:system|camera|network)|"
    r"plate\s+(?:reader|recognition|capture)\s+(?:system|camera)|"
    r"Flock\s+Safety|Flock\s+Group|Vigilant|"
    r"license\s+plate\s+recognition)\b",
    re.IGNORECASE,
)

_ALPR_ARREST_PIPELINE_RE = re.compile(
    r"\b(?:(?:ALPR|LPR)\s+(?:hit|alert|detection)\s+(?:resulted?\s+in|led\s+to|triggered?|caused?)\s+"
    r"(?:arrest|detention|custody|booking)|"
    r"arrested?\s+(?:following|after|based\s+on)\s+(?:an?\s+)?(?:ALPR|LPR|plate\s+reader)\s+(?:hit|alert|detection)|"
    r"(?:ALPR|LPR)\s+(?:triggered?|initiated?)\s+(?:traffic\s+stop|contact|detention)\s+"
    r"(?:resulting?\s+in|that\s+led\s+to)\s+(?:arrest|custody|booking)|"
    r"hotlist\s+(?:match|hit|alert)\s+(?:triggered?|led\s+to)\s+(?:arrest|stop|detention))\b",
    re.IGNORECASE,
)

_ALPR_ATP_SAFEGUARD_RE = re.compile(
    r"\b(?:ability.to.pay\s+(?:protocol|procedure|requirement|standard)\s+(?:for|after|following)\s+"
    r"(?:ALPR|LPR|hotlist)\s+(?:arrest|detention)|"
    r"(?:ALPR|LPR|hotlist)\s+arrest\s+(?:protocol|procedure)\s+includes?\s+(?:ATP|Humphrey|financial\s+assessment)|"
    r"Humphrey\s+(?:compliance|finding|requirement)\s+(?:documented?|required?|conducted?)\s+"
    r"(?:following|after|for)\s+(?:ALPR|LPR|hotlist)\s+(?:arrest|detention|custody))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Policy silence on Humphrey compliance
# ---------------------------------------------------------------------------

_POLICY_DETENTION_RE = re.compile(
    r"\b(?:arrest\s+policy|detention\s+policy|custody\s+policy|"
    r"pretrial\s+(?:policy|protocol|procedure|release\s+policy)|"
    r"bail\s+(?:policy|schedule\s+policy|setting\s+policy|procedures?)|"
    r"release\s+(?:policy|protocol|procedure|decision)|"
    r"booking\s+(?:policy|procedure|protocol))\b",
    re.IGNORECASE,
)

_HUMPHREY_REFERENCE_RE = re.compile(
    r"\b(?:Humphrey|ability.to.pay\s+(?:requirement|standard|obligation|finding)|"
    r"In\s+re\s+Humphrey|8\s*Cal\.?\s*5th\s*1024|"
    r"indigenc(?:y|e)\s+(?:standard|finding|requirement)|"
    r"wealth.based\s+detention|"
    r"financial\s+circumstances?\s+(?:must\s+be|shall\s+be|required\s+to\s+be)\s+"
    r"(?:considered?|assessed?|evaluated?|documented?))\b",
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
        "id": f"legal:l32:pretrial_atp:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l32_pretrial_ability_to_pay",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: No ATP inquiry documented
# ---------------------------------------------------------------------------


def _check_no_atp_inquiry(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_bail_process = bool(_BAIL_CUSTODY_RE.search(text))
    has_bail_set = bool(_BAIL_AMOUNT_SET_RE.search(text))

    if not (has_bail_process and has_bail_set):
        return results

    if not _ATP_DOCUMENTED_RE.search(text):
        results.append(
            _make_finding(
                "bail-set-no-atp-inquiry",
                "Bail or pretrial custody documented without any ability-to-pay inquiry "
                "or Humphrey finding -- constitutional due process violation",
                "critical",
                {
                    "governance_layer": "atp_inquiry_absent",
                    "pattern_group": "A",
                    "statute": "In re Humphrey, 8 Cal.5th 1024 (2021); Cal. Const. art. I § 28(f)(3)",
                    "detail": (
                        "In re Humphrey (2021) requires an individualized ability-to-pay "
                        "assessment before imposing a bail amount a defendant cannot afford; "
                        "setting bail at a schedule amount without a documented ATP inquiry "
                        "converts a release condition into an unconstitutional detention order "
                        "that must be subjected to strict scrutiny; every agency document that "
                        "records a bail amount without an ATP finding is evidence of a Humphrey "
                        "violation and potential 42 U.S.C. § 1983 liability"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: ATP boilerplate / rubber-stamp
# ---------------------------------------------------------------------------


def _check_boilerplate_atp(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_bail = bool(_BAIL_CUSTODY_RE.search(text))

    if not has_bail:
        return results

    if _BOILERPLATE_ATP_RE.search(text):
        results.append(
            _make_finding(
                "atp-boilerplate-not-individualized",
                "ATP inquiry present but non-individualized -- bail schedule applied without "
                "documented individualized financial assessment",
                "high",
                {
                    "governance_layer": "atp_boilerplate",
                    "pattern_group": "B",
                    "statute": "In re Humphrey, 8 Cal.5th 1024 (2021)",
                    "detail": (
                        "Humphrey requires an individualized ability-to-pay determination; "
                        "applying a schedule amount without individualized financial inquiry "
                        "is a rubber-stamp that fails Humphrey's constitutional mandate; "
                        "the schedule may serve as a starting point but must be adjusted "
                        "downward when the defendant cannot afford the schedule amount"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Pretrial detention through alternative conditions
# ---------------------------------------------------------------------------


def _check_monitoring_fee_no_atp(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_monitoring_fee = bool(_ELECTRONIC_MONITORING_FEE_RE.search(text))

    if not has_monitoring_fee:
        return results

    if not _FEE_ATP_RE.search(text):
        results.append(
            _make_finding(
                "monitoring-fee-no-atp",
                "Electronic monitoring or supervision fee imposed as pretrial condition "
                "without documented ability-to-pay assessment",
                "critical",
                {
                    "governance_layer": "monitoring_fee_no_atp",
                    "pattern_group": "C",
                    "statute": "In re Humphrey, 8 Cal.5th 1024 (2021); Fourteenth Amendment",
                    "detail": (
                        "Humphrey's equal protection rationale applies to any pretrial "
                        "condition that effectively detains an indigent defendant while "
                        "releasing a wealthy one; an electronic monitoring fee that an "
                        "indigent defendant cannot pay operates as detention and requires "
                        "the same individualized ATP finding as cash bail; the fee schedule "
                        "must include a waiver process and the waiver must be documented"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: ALPR-to-bail pipeline without ATP safeguard
# ---------------------------------------------------------------------------


def _check_alpr_pipeline_no_atp(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_pipeline = bool(_ALPR_ARREST_PIPELINE_RE.search(text))

    if not (has_alpr and has_pipeline):
        return results

    if not _ALPR_ATP_SAFEGUARD_RE.search(text):
        results.append(
            _make_finding(
                "alpr-arrest-pipeline-no-atp-safeguard",
                "ALPR or hotlist hit triggers arrest and custody without documented "
                "ability-to-pay protocol in downstream pretrial process",
                "critical",
                {
                    "governance_layer": "alpr_pipeline_atp_gap",
                    "pattern_group": "D",
                    "statute": (
                        "In re Humphrey, 8 Cal.5th 1024 (2021); "
                        "Civil Code 1798.90.51 (SB 34); "
                        "42 U.S.C. § 1983"
                    ),
                    "detail": (
                        "An ALPR or hotlist-triggered arrest pipeline that lacks a "
                        "documented Humphrey compliance protocol compounds the Ferguson "
                        "pattern and the Humphrey violation: the automated enforcement "
                        "system generates arrests at scale, and each arrest generates a "
                        "pretrial custody decision that must but may not comply with "
                        "Humphrey; the absence of an ATP protocol in the ALPR operations "
                        "manual or arrest procedure is evidence that the department has "
                        "not addressed the constitutional requirement that ALPR-triggered "
                        "arrests satisfy"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Policy silence on Humphrey
# ---------------------------------------------------------------------------


def _check_policy_humphrey_silence(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_policy = bool(_POLICY_DETENTION_RE.search(text))

    if not has_policy:
        return results

    if not _HUMPHREY_REFERENCE_RE.search(text):
        results.append(
            _make_finding(
                "policy-silent-on-humphrey",
                "Agency detention or pretrial release policy does not reference "
                "In re Humphrey or ability-to-pay requirements",
                "high",
                {
                    "governance_layer": "policy_humphrey_silence",
                    "pattern_group": "E",
                    "statute": "In re Humphrey, 8 Cal.5th 1024 (2021)",
                    "detail": (
                        "An agency arrest, detention, or pretrial release policy that "
                        "does not reference In re Humphrey or ability-to-pay requirements "
                        "signals that the agency has not incorporated the 2021 California "
                        "Supreme Court mandate into its operational procedures; this policy "
                        "gap creates systematic Humphrey violations in every pretrial "
                        "custody decision the agency makes"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Detect In re Humphrey ability-to-pay omissions in a public agency document.

    Args:
        doc: Document dict with text in 'text', 'content', 'body', or 'raw_text'.

    Returns:
        List of anomaly findings; empty list if no ATP omission patterns detected.
    """
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_no_atp_inquiry(text))
    findings.extend(_check_boilerplate_atp(text))
    findings.extend(_check_monitoring_fee_no_atp(text))
    findings.extend(_check_alpr_pipeline_no_atp(text))
    findings.extend(_check_policy_humphrey_silence(text))
    return findings
