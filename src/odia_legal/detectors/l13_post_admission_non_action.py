"""L-13 Post-Admission Non-Action detector.

Implements Schwartz Monell Element Three: litigation discovery information with
municipal failure to act.  Detects five non-action pattern clusters in
public-agency records following admissions, acknowledgments, or disclosures
obtained through litigation, discovery, or administrative proceedings.

  A. Admission on record                    (rules 1-3)
     Formal admission or acknowledgment in litigation, discovery, or
     administrative context without documented remediation.

  B. Committed-but-not-executed             (rules 4-6)
     Explicit commitment to policy review, training, or operational change
     documented without evidence of execution.

  C. Compliance addendum admission          (rules 7-9)
     Admission of non-possession or non-compliance with required federal
     compliance addenda (CJIS Security Addendum) while covered operations
     continue.

  D. Disclosure-and-continued-use          (rules 10-12)
     Operational data (query volumes, ALPR usage patterns, surveillance
     metrics) disclosed through CPRA or discovery without governance
     response or policy modification.

  E. Known-and-continued                   (rules 13-15)
     Documented knowledge of policy non-compliance (BWC, retention, use
     policy) without remediation timeline or operational correction.

Rule prefix: l13:post-admission-{pattern}
Severity: critical -- operational change committed with continued practice;
                      CJIS coverage gap admitted while covered operations continue
          high     -- admission without remediation; commitment not executed;
                      federal compliance gap; disclosure-and-continued-use
          medium   -- procedural-only admission framing; surveillance disclosure
                      without governance; known non-compliance without timeline

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Admission on record
# ---------------------------------------------------------------------------

_FORMAL_ADMISSION_RE = re.compile(
    r"\b(?:admitted\s+(?:in|during|through|at)\s+(?:deposition|litigation|trial|hearing|arbitration)|"
    r"admission\s+of\s+(?:record|fact|practice|policy)|"
    r"responses?\s+to\s+(?:requests?\s+for\s+admission|RFA)|"
    r"deposition\s+(?:testimony\s+)?(?:confirmed?|admitted?|acknowledged?)|"
    r"stipulated?\s+(?:to\s+)?(?:the\s+)?facts?\s+(?:that|showing)|"
    r"agreed\s+(?:statement|facts?)\s+(?:that|showing)|"
    r"conceded?\s+(?:in|during|through|at)\s+(?:deposition|litigation|arbitration|hearing))\b",
    re.IGNORECASE,
)

_ACKNOWLEDGMENT_RE = re.compile(
    r"\b(?:acknowledged?\s+(?:the\s+)?(?:practice|policy|procedure|pattern|conduct|violation)|"
    r"recognized?\s+(?:the\s+)?(?:practice|policy|procedure|pattern|inadequacy|deficiency)|"
    r"accepted?\s+(?:the\s+)?(?:finding|conclusion|determination|recommendation)|"
    r"confirmed?\s+(?:the\s+)?(?:existence|practice|policy|pattern|violation))\b",
    re.IGNORECASE,
)

_REMEDIATION_COMPLETE_RE = re.compile(
    r"\b(?:policy\s+(?:was\s+)?(?:revised?|updated?|amended?|changed?)|"
    r"training\s+(?:was\s+)?(?:conducted?|completed?|delivered?|provided?)|"
    r"corrective\s+action\s+(?:was\s+)?(?:taken|completed?|implemented?|executed?)|"
    r"procedure\s+(?:was\s+)?(?:changed?|updated?|revised?|amended?)|"
    r"operational\s+change\s+(?:was\s+)?(?:implemented?|made|completed?|executed?))\b",
    re.IGNORECASE,
)

_PROCEDURAL_FRAME_RE = re.compile(
    r"\b(?:without\s+admitting?\s+(?:liability|wrongdoing|fault)|"
    r"not\s+an\s+admission\s+of\s+(?:liability|wrongdoing|fault)|"
    r"admission\s+(?:is\s+)?(?:limited\s+to|only\s+for\s+purposes?\s+of)|"
    r"stipulation?\s+(?:is\s+)?for\s+purposes?\s+of\s+(?:this|the)\s+(?:case|proceeding|litigation)|"
    r"solely\s+for\s+(?:purposes?\s+of\s+)?settlement|for\s+settlement\s+purposes?\s+only)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: Committed-but-not-executed
# ---------------------------------------------------------------------------

_POLICY_COMMITMENT_RE = re.compile(
    r"\b(?:will\s+(?:review|revise?|update?|amend?)\s+(?:the\s+)?policy|"
    r"commit(?:ted|s|ting)?\s+to\s+(?:review(?:ing)?|revis(?:e|ing)|updat(?:e|ing)|amend(?:ing)?)\s+(?:the\s+)?policy|"
    r"agree(?:d|s|ing)?\s+to\s+(?:review|revise?|update?|amend?)\s+(?:the\s+)?policy|"
    r"policy\s+(?:review|revision|update)\s+(?:is\s+)?(?:planned?|scheduled?|forthcoming|pending|anticipated?)|"
    r"promis(?:ed?|ing|es?)\s+to\s+(?:review|revise?|update?|amend?)\s+(?:the\s+)?policy)\b",
    re.IGNORECASE,
)

_TRAINING_COMMITMENT_RE = re.compile(
    r"\b(?:will\s+(?:conduct?|provide?|deliver?|implement?)\s+(?:additional\s+)?training|"
    r"commit(?:ted|s|ting)?\s+to\s+(?:conduct(?:ing)?|provid(?:e|ing)|deliver(?:ing)?)\s+training|"
    r"agree(?:d|s|ing)?\s+to\s+(?:conduct?|provide?|deliver?)\s+(?:additional\s+)?training|"
    r"training\s+(?:is\s+)?(?:planned?|scheduled?|forthcoming|pending|anticipated?)|"
    r"officer\s+training\s+(?:will\s+be|is\s+)?(?:planned?|scheduled?|forthcoming|pending))\b",
    re.IGNORECASE,
)

_OPERATIONAL_COMMITMENT_RE = re.compile(
    r"\b(?:will\s+(?:implement?|change?|discontinue?|suspend?|modify)\s+(?:the\s+)?(?:practice|procedure|operation|system)|"
    r"commit(?:ted|s|ting)?\s+to\s+(?:implement(?:ing)?|chang(?:e|ing)|discontinu(?:e|ing)|modif(?:y|ying))\s+(?:the\s+)?(?:practice|procedure)|"
    r"agree(?:d|s|ing)?\s+to\s+(?:implement?|change?|discontinue?|modify)\s+(?:the\s+)?(?:practice|procedure|operation)|"
    r"operational\s+change\s+(?:is\s+)?(?:planned?|scheduled?|forthcoming|pending|anticipated?)|"
    r"promis(?:ed?|ing|es?)\s+to\s+(?:change?|discontinue?|modify|implement?)\s+(?:the\s+)?(?:practice|procedure|operation))\b",
    re.IGNORECASE,
)

_CONTINUED_PRACTICE_RE = re.compile(
    r"\b(?:continues?\s+to\s+(?:use|deploy|employ|practice|operate|conduct?)|"
    r"(?:policy|practice|procedure|system)\s+remains?\s+in\s+(?:place|effect|use|operation)|"
    r"no\s+(?:change|modification|revision)\s+(?:has\s+been\s+made|was\s+made)\s+to\s+(?:the\s+)?(?:policy|practice|procedure|system)|"
    r"unchanged\s+(?:policy|practice|procedure|operation)|"
    r"(?:has|have)\s+not\s+(?:been\s+)?(?:discontinued?|suspended?|modified?|changed?))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Compliance addendum admission
# ---------------------------------------------------------------------------

_CJIS_RE = re.compile(
    r"\b(?:CJIS|Criminal\s+Justice\s+Information\s+Services|CJIS\s+Security\s+(?:Policy|Addendum|Agreement)|"
    r"FBI\s+CJIS|federal\s+CJIS|CJIS\s+compliance|CJIS\s+certification|CJIS\s+covered)\b",
    re.IGNORECASE,
)

_ADDENDUM_RE = re.compile(
    r"\b(?:security\s+addendum|CJIS\s+addendum|addendum\s+to\s+(?:the\s+)?(?:contract|agreement|MSA)|"
    r"federal\s+compliance\s+addendum|required\s+addendum|vendor\s+(?:security\s+)?addendum|"
    r"NCIC\s+addendum|criminal\s+justice\s+addendum)\b",
    re.IGNORECASE,
)

_NON_POSSESSION_RE = re.compile(
    r"\b(?:does?\s+not\s+(?:have|possess|hold)\s+(?:a\s+)?(?:signed?|executed?|current?|valid?)\s+(?:addendum|agreement|certification)|"
    r"unable\s+to\s+(?:locate|produce|provide|confirm)\s+(?:the\s+)?(?:addendum|agreement|certification)|"
    r"no\s+(?:signed?|executed?|current?)\s+(?:addendum|agreement)\s+(?:on\s+file|found?|located?|present)|"
    r"addendum\s+(?:was|is)\s+not\s+(?:on\s+file|available|present|executed?|signed?)|"
    r"not\s+in\s+possession\s+of\s+(?:the\s+)?(?:required?|federal|CJIS)\s+(?:addendum|agreement|certification)|"
    r"failed\s+to\s+(?:execute|obtain|maintain|keep|retain)\s+(?:the\s+)?(?:required?|CJIS)\s+(?:addendum|agreement))\b",
    re.IGNORECASE,
)

_CJIS_COVERED_OPERATION_RE = re.compile(
    r"\b(?:body.worn\s+camera|BWC|AXON|Motorola\s+WatchGuard|law\s+enforcement\s+(?:data|records)|"
    r"criminal\s+justice\s+(?:data|records|information)|NCIC|fingerprint\s+(?:data|records)|"
    r"arrest\s+records?|criminal\s+history\s+(?:data|records)|biometric\s+(?:data|records)|"
    r"rap\s+(?:sheet|back|back\s+system))\b",
    re.IGNORECASE,
)

_FEDERAL_COMPLIANCE_GAP_RE = re.compile(
    r"\b(?:non.?compliant?\s+with\s+(?:federal|CJIS|FBI)|"
    r"failed\s+to\s+comply\s+with\s+(?:federal|CJIS)|"
    r"not\s+in\s+compliance\s+with\s+(?:federal|CJIS|FBI)|"
    r"compliance\s+gap\s+(?:with\s+)?(?:federal|CJIS)|"
    r"does?\s+not\s+meet\s+(?:the\s+)?(?:federal|CJIS|required?)\s+(?:standard|requirement|obligation))\b",
    re.IGNORECASE,
)

_REMEDIATION_PLAN_RE = re.compile(
    r"\b(?:remediation\s+(?:plan|timeline|schedule|roadmap)|"
    r"compliance\s+(?:plan|timeline|schedule|deadline|roadmap)|"
    r"corrective\s+action\s+(?:plan|timeline|schedule)|"
    r"target\s+(?:date|deadline)\s+for\s+(?:compliance|remediation|correction)|"
    r"within\s+(?:\d+)\s+(?:days?|weeks?|months?)\s+(?:of|from|after)\s+(?:this|the)\s+(?:order|finding|decision))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Disclosure-and-continued-use
# ---------------------------------------------------------------------------

_CPRA_DISCLOSURE_RE = re.compile(
    r"\b(?:in\s+response\s+to\s+(?:a\s+)?(?:CPRA(?:\s+public\s+records?)?|public\s+records?)\s+request|"
    r"produced?\s+(?:in|through|via|pursuant\s+to)\s+(?:CPRA|public\s+records?|discovery)|"
    r"disclosed?\s+(?:in\s+response\s+to|through|via|pursuant\s+to)\s+(?:CPRA|public\s+records?|discovery)|"
    r"released?\s+pursuant\s+to\s+(?:CPRA|(?:Gov(?:ernment)?|Cal\.)\s+Code)|"
    r"obtained?\s+(?:through|via)\s+(?:CPRA|public\s+records?|discovery)\s+request)\b",
    re.IGNORECASE,
)

_QUERY_VOLUME_RE = re.compile(
    r"\b(?:query\s+(?:ratio|volume|count|log|data|statistics?|records?)|"
    r"(?:\d[\d,]*)\s+(?:queries|lookups?|searches?)\s+to\s+(?:\d[\d,]*)|"
    r"ALPR\s+(?:query|search|lookup|hit)\s+(?:data|volume|ratio|count|log)|"
    r"database\s+(?:query|access)\s+(?:log|record|count|volume|data)|"
    r"(?:\d[\d,]*)\s+(?:queries|lookups?|searches?)\s+by\s+(?:one\s+)?(?:officer|agency|department))\b",
    re.IGNORECASE,
)

_ALPR_USE_DATA_RE = re.compile(
    r"\b(?:ALPR\s+(?:usage|data|records?|logs?|query\s+data)|"
    r"license\s+plate\s+reader\s+(?:data|records?|logs?|usage)|"
    r"Flock\s+(?:Safety\s+)?(?:data|records?|logs?|query|queries|searches?)|"
    r"plate\s+(?:query|search|lookup|hit)\s+(?:data|records?|logs?))\b",
    re.IGNORECASE,
)

_GOVERNANCE_MODIFICATION_RE = re.compile(
    r"\b(?:policy\s+(?:was\s+)?(?:updated?|revised?|amended?|changed?)\s+(?:to\s+)?(?:address|reflect|limit|restrict)|"
    r"governance\s+(?:framework|policy|procedure)\s+(?:was\s+)?(?:updated?|revised?|adopted?|implemented?)|"
    r"usage\s+(?:policy|limit|restriction|guideline)\s+(?:was\s+)?(?:established?|adopted?|implemented?)|"
    r"query\s+(?:limit|cap|restriction|guideline)\s+(?:was\s+)?(?:established?|adopted?|implemented?))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Known-and-continued
# ---------------------------------------------------------------------------

_BWC_POLICY_RE = re.compile(
    r"\b(?:body.worn\s+camera\s+policy|BWC\s+policy|body\s+camera\s+policy|"
    r"Policy\s+426(?:\.5|5\b)|"
    r"BWC\s+(?:program|deployment|usage|retention|data)|"
    r"body\s+camera\s+(?:footage|data|retention|program|policy))\b",
    re.IGNORECASE,
)

_KNOWN_VIOLATION_RE = re.compile(
    r"\b(?:acknowledge(?:d|s)?\s+(?:the\s+)?(?:non.?compliance|violation|failure\s+to\s+comply|deficiency)|"
    r"admitted?\s+(?:to\s+)?(?:the\s+)?(?:non.?compliance|not\s+comply(?:ing)?|failing\s+to\s+comply)|"
    r"aware\s+that\s+(?:the\s+)?(?:policy|procedure|system|practice)\s+(?:is|was)\s+not\s+(?:compliant|in\s+compliance)|"
    r"recognized?\s+(?:the\s+)?(?:non.?compliance|violation|deficiency)|"
    r"confirmed?\s+that\s+(?:the\s+)?(?:agency|department|officer|system)\s+(?:is|was)\s+not\s+in\s+compliance)\b",
    re.IGNORECASE,
)

_CONTINUED_OPERATION_RE = re.compile(
    r"\b(?:continues?\s+to\s+(?:use|deploy|employ|operate|conduct?)|"
    r"(?:program|system|practice|policy)\s+remains?\s+in\s+(?:place|effect|operation|use)|"
    r"no\s+(?:change|modification)\s+(?:has\s+been\s+made|was\s+made)\s+to\s+(?:the\s+)?(?:program|system|practice)|"
    r"(?:has|have)\s+not\s+(?:been\s+)?(?:discontinued?|suspended?|modified?|terminated?))\b",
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
        "id": f"legal:l13:post_admission_non_action:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l13_post_admission_non_action",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Admission on record
# ---------------------------------------------------------------------------


def _check_admission_on_record(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_formal_admission = bool(_FORMAL_ADMISSION_RE.search(text))
    has_acknowledgment = bool(_ACKNOWLEDGMENT_RE.search(text))

    if has_formal_admission and not _REMEDIATION_COMPLETE_RE.search(text):
        results.append(
            _make_finding(
                "admission-no-remediation",
                "Formal admission in litigation or administrative proceeding without documented "
                "remediation (Schwartz Element 3: litigation discovery with municipal failure to act)",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "A",
                    "detail": (
                        "Schwartz (Monell's Untapped Potential) identifies litigation-discovery admissions "
                        "as the strongest evidentiary substrate for Monell Element Three; a formal admission "
                        "without documented remediation establishes that the municipality possessed actionable "
                        "knowledge and took no operational response"
                    ),
                },
            )
        )

    if has_acknowledgment and not _REMEDIATION_COMPLETE_RE.search(text):
        results.append(
            _make_finding(
                "acknowledgment-no-operational-response",
                "Agency acknowledgment of practice or policy issue without documented operational response",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "A",
                    "detail": (
                        "Acknowledgment of a deficient practice or policy without an operational response "
                        "is the structural definition of deliberate indifference in Monell Element Three -- "
                        "the agency knew (via its own acknowledgment) and took no remedial action"
                    ),
                },
            )
        )

    if (has_formal_admission or has_acknowledgment) and _PROCEDURAL_FRAME_RE.search(
        text
    ):
        results.append(
            _make_finding(
                "admission-procedurally-framed-only",
                "Admission or acknowledgment wrapped in procedural-only limiting language "
                "(without-admission-of-liability framing deflects substantive accountability)",
                "medium",
                {
                    "schwartz_element": 3,
                    "pattern_group": "A",
                    "detail": (
                        "Procedural framing of admissions ('without admitting liability', 'for settlement "
                        "purposes only') is a Schwartz-identified mechanism for avoiding the operational "
                        "accountability consequences that substantive admissions would otherwise trigger; "
                        "the framing prevents the admission from translating into Monell Element Three substrate"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: Committed-but-not-executed
# ---------------------------------------------------------------------------


def _check_committed_not_executed(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    if _POLICY_COMMITMENT_RE.search(text) and not _REMEDIATION_COMPLETE_RE.search(text):
        results.append(
            _make_finding(
                "policy-review-committed-not-executed",
                "Explicit commitment to policy review documented without evidence of execution",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "B",
                    "detail": (
                        "A committed policy review without execution documentation indicates the agency "
                        "obtained knowledge, committed to a remedial path, and failed to execute; "
                        "this two-stage failure (knowledge plus broken commitment) strengthens the "
                        "deliberate indifference theory beyond a simple failure-to-act pattern"
                    ),
                },
            )
        )

    if _TRAINING_COMMITMENT_RE.search(text) and not _REMEDIATION_COMPLETE_RE.search(
        text
    ):
        results.append(
            _make_finding(
                "training-committed-not-delivered",
                "Explicit commitment to officer training documented without evidence of delivery or completion",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "B",
                    "detail": (
                        "A training commitment without delivery documentation signals the failure-to-train "
                        "Monell theory at the Element Three level: the agency knew training was needed "
                        "(it committed to providing it) and failed to deliver"
                    ),
                },
            )
        )

    if _OPERATIONAL_COMMITMENT_RE.search(text) and _CONTINUED_PRACTICE_RE.search(text):
        results.append(
            _make_finding(
                "operational-change-announced-not-implemented",
                "Operational change committed or announced while document also reflects continued use "
                "of the same practice (commitment plus continued practice -- strongest Monell Element 3 signal)",
                "critical",
                {
                    "schwartz_element": 3,
                    "pattern_group": "B",
                    "detail": (
                        "The simultaneous presence of an operational change commitment and evidence of "
                        "continued practice is the most powerful Schwartz Element Three signal: "
                        "the agency announced it would change and the record shows it did not; "
                        "this is deliberate indifference in its most documentable form"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Compliance addendum admission
# ---------------------------------------------------------------------------


def _check_compliance_addendum_admission(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_cjis = bool(_CJIS_RE.search(text))
    has_addendum = bool(_ADDENDUM_RE.search(text))
    has_non_possession = bool(_NON_POSSESSION_RE.search(text))
    has_federal_gap = bool(_FEDERAL_COMPLIANCE_GAP_RE.search(text))

    if has_cjis and has_non_possession and _CJIS_COVERED_OPERATION_RE.search(text):
        results.append(
            _make_finding(
                "cjis-addendum-non-possession-continued-use",
                "CJIS Security Addendum non-possession admitted while CJIS-covered operation continues "
                "(D-04 Compliance Addendum Admission pattern)",
                "critical",
                {
                    "schwartz_element": 3,
                    "pattern_group": "C",
                    "statute": "CJIS Security Policy v5.9+",
                    "detail": (
                        "CJIS Security Policy requires all agencies and vendors handling criminal justice "
                        "information to execute and maintain a Security Addendum; non-possession while "
                        "continuing CJIS-covered operations (BWC, records, biometrics) establishes that "
                        "the agency obtained knowledge of the federal compliance gap and failed to cure it -- "
                        "Schwartz Element Three at the federal compliance layer"
                    ),
                },
            )
        )

    if (
        (has_cjis or has_addendum)
        and has_federal_gap
        and not _REMEDIATION_PLAN_RE.search(text)
    ):
        results.append(
            _make_finding(
                "federal-compliance-gap-no-remediation-plan",
                "Federal compliance gap identified without remediation plan or timeline",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "C",
                    "detail": (
                        "A federal compliance gap without a documented remediation plan establishes "
                        "knowledge of the obligation and absence of a corrective path; "
                        "in the CJIS context this is an ongoing admission that federal criminal justice "
                        "data standards are not being met while operations continue"
                    ),
                },
            )
        )

    if (
        has_addendum
        and not has_non_possession
        and not _REMEDIATION_COMPLETE_RE.search(text)
    ):
        if has_cjis or has_federal_gap:
            results.append(
                _make_finding(
                    "addendum-required-not-executed",
                    "Required federal compliance addendum identified as an obligation without evidence "
                    "of execution or completion",
                    "high",
                    {
                        "schwartz_element": 3,
                        "pattern_group": "C",
                        "detail": (
                            "Reference to a required addendum without execution documentation indicates "
                            "the agency identified the federal compliance obligation and failed to execute "
                            "the required instrument; this is the structural signature of "
                            "acknowledged-obligation-not-fulfilled in federal compliance contexts"
                        ),
                    },
                )
            )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Disclosure-and-continued-use
# ---------------------------------------------------------------------------


def _check_disclosure_continued_use(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_disclosure = bool(_CPRA_DISCLOSURE_RE.search(text))

    if not has_disclosure:
        return results

    if _QUERY_VOLUME_RE.search(text) and not _GOVERNANCE_MODIFICATION_RE.search(text):
        results.append(
            _make_finding(
                "query-volume-disclosed-no-policy-modification",
                "Query volume or ratio data disclosed through CPRA or discovery without documented "
                "policy modification (disclosure-and-continued-use pattern)",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "D",
                    "detail": (
                        "Disclosure of query volume data without governance modification "
                        "operationalizes the Schwartz disclosure-and-continued-use pattern: "
                        "the query pattern is public record and no policy response has occurred; "
                        "this establishes Monell Element Three knowledge-without-action at the "
                        "ALPR/database-access layer"
                    ),
                },
            )
        )

    if _ALPR_USE_DATA_RE.search(text) and not _GOVERNANCE_MODIFICATION_RE.search(text):
        results.append(
            _make_finding(
                "alpr-data-disclosed-continued-use",
                "ALPR usage data or query records disclosed through CPRA without governance "
                "policy modification or usage restriction",
                "high",
                {
                    "schwartz_element": 3,
                    "pattern_group": "D",
                    "detail": (
                        "ALPR usage data disclosed without policy modification indicates the agency "
                        "has made its surveillance practice public without treating that disclosure "
                        "as a governance trigger; Schwartz Element Three applies where the "
                        "disclosure itself provides constructive notice of the practice pattern"
                    ),
                },
            )
        )

    if not _QUERY_VOLUME_RE.search(text) and not _ALPR_USE_DATA_RE.search(text):
        if not _GOVERNANCE_MODIFICATION_RE.search(text):
            results.append(
                _make_finding(
                    "surveillance-disclosure-no-governance-response",
                    "Surveillance or operational data disclosed through public records process without "
                    "documented governance response",
                    "medium",
                    {
                        "schwartz_element": 3,
                        "pattern_group": "D",
                        "detail": (
                            "Disclosure of operational surveillance data without governance response "
                            "is a generalized Schwartz Element Three signal: the agency produced records "
                            "about its own practices and the production did not trigger a policy review; "
                            "the absence of review following disclosure is itself a deliberate indifference marker"
                        ),
                    },
                )
            )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Known-and-continued
# ---------------------------------------------------------------------------


def _check_known_and_continued(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_known_violation = bool(_KNOWN_VIOLATION_RE.search(text))

    if (
        _BWC_POLICY_RE.search(text)
        and has_known_violation
        and _CONTINUED_OPERATION_RE.search(text)
    ):
        results.append(
            _make_finding(
                "bwc-policy-noncompliance-known-continued",
                "BWC policy non-compliance acknowledged while body-worn camera program continues "
                "without remediation (Policy 426.5 known-and-continued pattern)",
                "critical",
                {
                    "schwartz_element": 3,
                    "pattern_group": "E",
                    "detail": (
                        "Policy 426.5 BWC non-compliance acknowledged and program continued without "
                        "remediation establishes the strongest Schwartz Element Three substrate at the "
                        "BWC layer: knowledge of non-compliance is documented, the program continues, "
                        "and no corrective action closed the loop -- deliberate indifference in its "
                        "most documentable form at the operational level"
                    ),
                },
            )
        )

    if has_known_violation and _CONTINUED_OPERATION_RE.search(text):
        if not _BWC_POLICY_RE.search(text):
            results.append(
                _make_finding(
                    "policy-violation-documented-ongoing",
                    "Policy violation or non-compliance documented while the violating practice "
                    "continues without correction",
                    "high",
                    {
                        "schwartz_element": 3,
                        "pattern_group": "E",
                        "detail": (
                            "Documented knowledge of a policy violation alongside evidence of continued "
                            "practice is the textbook Monell deliberate indifference pattern at the "
                            "Element Three level; the agency has constructive knowledge of the violation "
                            "and has not corrected the operational condition"
                        ),
                    },
                )
            )

    if (
        has_known_violation
        and not _REMEDIATION_PLAN_RE.search(text)
        and not _CONTINUED_OPERATION_RE.search(text)
    ):
        results.append(
            _make_finding(
                "known-noncompliance-no-remediation-plan",
                "Non-compliance or violation acknowledged without remediation plan, timeline, or "
                "corrective action schedule",
                "medium",
                {
                    "schwartz_element": 3,
                    "pattern_group": "E",
                    "detail": (
                        "Acknowledged non-compliance without a remediation timeline is a Schwartz "
                        "Element Three marker at the planning level: the agency has identified the "
                        "deficiency but has not established a path to correction; "
                        "absence of a remediation plan following acknowledgment is itself evidence "
                        "that the agency does not treat the acknowledged violation as requiring action"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Run L-13 Post-Admission Non-Action detection on a single document."""
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_admission_on_record(text))
    findings.extend(_check_committed_not_executed(text))
    findings.extend(_check_compliance_addendum_admission(text))
    findings.extend(_check_disclosure_continued_use(text))
    findings.extend(_check_known_and_continued(text))

    return findings
