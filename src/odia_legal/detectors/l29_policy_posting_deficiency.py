"""L-29 Policy Posting Deficiency detector.

Detects failure by ALPR operators to satisfy the public-accessibility
requirement of Civil Code 1798.90.52(a) (SB 34), which requires that an
ALPR operator's usage policy be publicly posted and kept current.

  A. Policy not publicly accessible              (rules 1-3)
     ALPR deployment referenced without a corresponding public URL,
     website posting reference, or publicly available policy document.

  B. Policy content deficiency                   (rules 4-6)
     Policy document lacks required statutory elements: purpose limitation,
     authorized uses, retention period, access controls, or audit mechanism.

  C. Policy not updated after capability change  (rules 7-9)
     Vendor substitution, system expansion, or new use-case adopted
     without documented policy update to reflect the changed deployment.

  D. Multi-agency deployment without policies    (rules 10-12)
     Shared, networked, or inter-agency ALPR deployment without
     individual agency policies for each participating operator.

  E. Grant-funded deployment without compliance  (rules 13-15)
     JAG, COPS, SLESA, or other federally funded ALPR deployment
     without documented policy compliance meeting grant requirements.

Rule prefix: l29:policy-posting-{pattern}
Severity: critical -- deployment without any posted policy;
                      federal-grant ALPR without required compliance docs
          high     -- policy content deficiency (missing required elements);
                      shared deployment without individual agency policies
          medium   -- policy not updated after capability change;
                      policy on file but not publicly accessible

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Policy not publicly accessible
# ---------------------------------------------------------------------------

_ALPR_DEPLOYMENT_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+(?:reader|recognition)|"
    r"license\s+plate\s+reader|LPR\s+(?:system|camera|network|deployment)|"
    r"plate\s+(?:reader|recognition|capture)\s+(?:system|camera)|"
    r"fixed\s+ALPR|mobile\s+ALPR|Flock\s+Safety|Flock\s+Group|"
    r"Axon\s+(?:ALPR|LPR|camera)|Motorola\s+(?:ALPR|Vigilant)|"
    r"license\s+plate\s+recognition\s+system)\b",
    re.IGNORECASE,
)

_PUBLIC_POSTING_RE = re.compile(
    r"\b(?:posted?\s+(?:on\s+(?:the\s+)?(?:website|web|internet|public\s+website)|"
    r"publicly|online|at\s+(?:the\s+)?\w+\.(?:gov|org|us))|"
    r"available\s+(?:on|at|via)\s+(?:the\s+)?(?:website|web|internet|public)|"
    r"accessible\s+(?:on\s+(?:the\s+)?(?:website|public\s+website)|to\s+the\s+public)|"
    r"public\s+website\s+posting|web\s+posting\s+required?|"
    r"published?\s+(?:on|at)\s+(?:the\s+)?(?:website|web|internet))\b",
    re.IGNORECASE,
)

_POLICY_ON_FILE_RE = re.compile(
    r"\b(?:policy\s+(?:is\s+)?on\s+file|available\s+upon\s+request|"
    r"kept\s+on\s+file|maintained?\s+(?:on\s+file|internally|in.?house)|"
    r"available\s+at\s+(?:the\s+)?(?:department|office|station|records\s+division)|"
    r"not\s+(?:yet\s+)?(?:posted|published|made\s+available|accessible))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: Policy content deficiency
# ---------------------------------------------------------------------------

_POLICY_PURPOSE_RE = re.compile(
    r"\b(?:purpose\s+(?:of\s+(?:the\s+)?(?:ALPR|LPR|system|policy)|limitation)|"
    r"authorized\s+(?:use|purpose|function)|"
    r"permissible\s+(?:use|purpose)|"
    r"use\s+limitation|scope\s+of\s+(?:use|deployment))\b",
    re.IGNORECASE,
)

_RETENTION_SCHEDULE_RE = re.compile(
    r"\b(?:retention\s+(?:period|schedule|policy|limit|cap)|"
    r"data\s+(?:retention|storage\s+limit|purge|deletion)|"
    r"sixty.?day|60.?day\s+(?:retention|limit|cap)|"
    r"stored?\s+for\s+(?:no\s+more\s+than\s+)?(?:\d+\s+days?)|"
    r"purged?\s+(?:after|within|at)\s+(?:\d+\s+days?|sixty\s+days?))\b",
    re.IGNORECASE,
)

_ACCESS_CONTROL_RE = re.compile(
    r"\b(?:access\s+(?:control|restriction|limitation|log|audit)|"
    r"authorized\s+personnel|who\s+(?:may|can)\s+access|"
    r"access\s+(?:is\s+)?limited\s+to|access\s+(?:requires?|restricted\s+to)|"
    r"query\s+(?:log|audit|restriction)|audit\s+trail|audit\s+log)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Policy not updated after capability change
# ---------------------------------------------------------------------------

_CAPABILITY_CHANGE_RE = re.compile(
    r"\b(?:new\s+(?:ALPR|LPR|camera|system|vendor|deployment)|"
    r"additional\s+(?:cameras?|ALPR|LPR|coverage)|"
    r"expanded\s+(?:deployment|coverage|network|system)|"
    r"vendor\s+(?:substitution|replacement|transition|change)|"
    r"replac(?:e(?:d)?|ing|ement)\s+(?:with|vendor|system)|"
    r"transition(?:ed|ing)?\s+to\s+(?:new|different|Axon|Motorola|Flock)|"
    r"upgrade(?:d)?\s+(?:the\s+)?(?:system|ALPR|platform|software))\b",
    re.IGNORECASE,
)

_POLICY_UPDATE_RE = re.compile(
    r"\b(?:policy\s+(?:was\s+)?(?:updated?|revised?|amended?|modified?)|"
    r"(?:updated?|revised?|amended?)\s+(?:the\s+)?(?:\w+\s+){0,5}policy|"
    r"policy\s+amendment|updated?\s+to\s+(?:reflect|include|name|cover)|"
    r"policy\s+review\s+(?:following|after|in\s+response\s+to))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Multi-agency deployment without policies
# ---------------------------------------------------------------------------

_MULTI_AGENCY_RE = re.compile(
    r"\b(?:regional\s+(?:ALPR|LPR|network|sharing|system)|"
    r"(?:inter.?agency|shared|collaborative|networked)\s+(?:ALPR|LPR|deployment|system)|"
    r"(?:multiple|several)\s+(?:agencies|departments|jurisdictions)\s+(?:share|access|use)|"
    r"data\s+sharing\s+(?:agreement|MOU|memorandum)\s+(?:for\s+)?ALPR|"
    r"regional\s+(?:data\s+sharing|access|network)|"
    r"fusion\s+center|RTTCC|real.?time\s+crime\s+center)\b",
    re.IGNORECASE,
)

_INDIVIDUAL_AGENCY_POLICY_RE = re.compile(
    r"\b(?:each\s+(?:agency|participating\s+agency|partner)\s+(?:has|maintains?|shall\s+maintain)\s+(?:its\s+own|a|an\s+individual)\s+policy|"
    r"individual\s+(?:agency|department)\s+(?:policies|usage\s+policy)|"
    r"separate\s+(?:policy|usage\s+policy)\s+for\s+each|"
    r"each\s+participating\s+(?:agency|jurisdiction)\s+shall\s+post)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Grant-funded deployment without compliance
# ---------------------------------------------------------------------------

_GRANT_FUNDING_RE = re.compile(
    r"\b(?:JAG|Edward\s+Byrne|Byrne\s+(?:Memorial\s+)?JAG|"
    r"COPS\s+(?:grant|office|program|technology\s+program)|"
    r"SLESA|State\s+Homeland\s+Security|SHSP|"
    r"Title\s+III|34\s+U\.S\.C\.\s*(?:§\s*)?10152|"
    r"federal\s+(?:grant|funding|assistance)\s+(?:for\s+)?(?:ALPR|LPR|surveillance)|"
    r"grant.?funded\s+(?:ALPR|LPR|surveillance|camera))\b",
    re.IGNORECASE,
)

_GRANT_COMPLIANCE_RE = re.compile(
    r"\b(?:grant\s+(?:compliance|requirement|condition|obligation)|"
    r"(?:required?|mandated?)\s+(?:by|under)\s+(?:the\s+)?grant|"
    r"grant\s+(?:terms?|conditions?)\s+(?:require?|mandate?|specify|include)|"
    r"federal\s+(?:compliance|requirement)\s+(?:met|satisfied|documented)|"
    r"JAG\s+anti.?supplanting|supplanting\s+(?:prohibition|restriction))\b",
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
        "id": f"legal:l29:policy_posting:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l29_policy_posting_deficiency",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Policy not publicly accessible
# ---------------------------------------------------------------------------


def _check_public_accessibility(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    if not has_alpr:
        return results

    if not _PUBLIC_POSTING_RE.search(text) and not _POLICY_ON_FILE_RE.search(text):
        results.append(
            _make_finding(
                "alpr-deployment-no-policy-reference",
                "ALPR deployment referenced without any usage policy posting or accessibility "
                "reference (Civil Code 1798.90.52(a) public-posting obligation unmet)",
                "critical",
                {
                    "governance_layer": "public_accessibility",
                    "pattern_group": "A",
                    "statute": "Civil Code 1798.90.52(a) (SB 34)",
                    "detail": (
                        "Civil Code 1798.90.52(a) requires ALPR operators to make their usage "
                        "policy publicly available on their website; a document that describes "
                        "an ALPR deployment without any reference to a posted or accessible "
                        "policy indicates the operator has not satisfied the public-accountability "
                        "requirement that the statute is designed to enforce"
                    ),
                },
            )
        )

    if _POLICY_ON_FILE_RE.search(text) and not _PUBLIC_POSTING_RE.search(text):
        results.append(
            _make_finding(
                "policy-on-file-not-posted",
                "ALPR usage policy kept on file or available upon request but not publicly "
                "posted on agency website as required by Civil Code 1798.90.52(a)",
                "medium",
                {
                    "governance_layer": "public_accessibility",
                    "pattern_group": "A",
                    "statute": "Civil Code 1798.90.52(a) (SB 34)",
                    "detail": (
                        "An ALPR usage policy that is 'on file' or 'available upon request' "
                        "does not satisfy Civil Code 1798.90.52(a); the statute requires the "
                        "policy to be publicly posted on the agency's website, not merely "
                        "available to those who know to ask for it"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: Policy content deficiency
# ---------------------------------------------------------------------------


def _check_content_deficiency(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    if not has_alpr:
        return results

    missing = []
    if not _POLICY_PURPOSE_RE.search(text):
        missing.append("purpose limitation / authorized uses")
    if not _RETENTION_SCHEDULE_RE.search(text):
        missing.append("retention period / data deletion schedule")
    if not _ACCESS_CONTROL_RE.search(text):
        missing.append("access controls / audit log requirements")

    if len(missing) >= 2:
        results.append(
            _make_finding(
                "policy-missing-required-elements",
                f"ALPR policy document lacks {len(missing)} required statutory elements: "
                + "; ".join(missing),
                "high",
                {
                    "governance_layer": "policy_content",
                    "pattern_group": "B",
                    "statute": "Civil Code 1798.90.51 (SB 34)",
                    "missing_elements": missing,
                    "detail": (
                        "Civil Code 1798.90.51 specifies the minimum required content of an "
                        "ALPR operator usage policy; a policy that omits purpose limitation, "
                        "retention schedule, or access controls is facially deficient and "
                        "fails to provide the accountability framework the statute requires"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Policy not updated after capability change
# ---------------------------------------------------------------------------


def _check_policy_not_updated(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_change = bool(_CAPABILITY_CHANGE_RE.search(text))

    if not (has_alpr and has_change):
        return results

    if not _POLICY_UPDATE_RE.search(text):
        results.append(
            _make_finding(
                "capability-change-no-policy-update",
                "ALPR capability change (new deployment, vendor substitution, or expansion) "
                "without documented policy update -- Civil Code 1798.90.52(a) requires "
                "current policy to reflect actual system in use",
                "medium",
                {
                    "governance_layer": "policy_currency",
                    "pattern_group": "C",
                    "statute": "Civil Code 1798.90.52(a) (SB 34)",
                    "detail": (
                        "The public-posting obligation of Civil Code 1798.90.52(a) requires "
                        "that the posted policy reflect the actual ALPR system currently in "
                        "operation; a capability change without a policy update creates a "
                        "gap between the nominal governance record and the operational reality"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Multi-agency deployment without individual policies
# ---------------------------------------------------------------------------


def _check_multi_agency_policy_gap(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_multi = bool(_MULTI_AGENCY_RE.search(text))
    if not has_multi:
        return results

    if not _INDIVIDUAL_AGENCY_POLICY_RE.search(text):
        results.append(
            _make_finding(
                "shared-alpr-no-individual-agency-policies",
                "Regional or inter-agency ALPR deployment without documented individual "
                "agency usage policies for each participating operator",
                "high",
                {
                    "governance_layer": "multi_agency",
                    "pattern_group": "D",
                    "statute": "Civil Code 1798.90.52(a) (SB 34)",
                    "detail": (
                        "Civil Code 1798.90.52(a) imposes the usage-policy obligation on each "
                        "ALPR operator individually; a regional or shared deployment under a "
                        "single umbrella policy that does not reflect each participating agency's "
                        "specific deployment fails to satisfy the per-operator requirement and "
                        "diffuses accountability across agencies in a way the statute does not permit"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Grant-funded deployment without compliance
# ---------------------------------------------------------------------------


def _check_grant_funded_compliance(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_alpr = bool(_ALPR_DEPLOYMENT_RE.search(text))
    has_grant = bool(_GRANT_FUNDING_RE.search(text))

    if not (has_alpr and has_grant):
        return results

    if not _GRANT_COMPLIANCE_RE.search(text):
        results.append(
            _make_finding(
                "grant-funded-alpr-no-compliance-documentation",
                "Federally grant-funded ALPR deployment without documented compliance with "
                "grant policy requirements (JAG/COPS civil rights and privacy conditions)",
                "critical",
                {
                    "governance_layer": "grant_compliance",
                    "pattern_group": "E",
                    "statute": "34 U.S.C. § 10152 (JAG); Civil Code 1798.90.52(a)",
                    "detail": (
                        "JAG and COPS grants attach civil-rights and privacy compliance "
                        "conditions to funded technology deployments; a grant-funded ALPR "
                        "deployment without documented compliance (usage policy, anti-supplanting "
                        "certification, civil rights review) creates simultaneous exposure under "
                        "both the federal grant conditions and California Civil Code 1798.90.52(a)"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Detect ALPR policy posting deficiency patterns in a public agency document.

    Args:
        doc: Document dict with text in 'text', 'content', 'body', or 'raw_text'.

    Returns:
        List of anomaly findings; empty list if no policy posting deficiencies detected.
    """
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_public_accessibility(text))
    findings.extend(_check_content_deficiency(text))
    findings.extend(_check_policy_not_updated(text))
    findings.extend(_check_multi_agency_policy_gap(text))
    findings.extend(_check_grant_funded_compliance(text))
    return findings
