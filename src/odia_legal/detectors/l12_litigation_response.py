"""L-12 Litigation Response vs Operational Review detector.

Implements Schwartz Monell Element Two: civil rights lawsuits with failure to
investigate.  Detects the gap between what an agency learns through civil rights
litigation and what it actually changes operationally.

The core doctrinal proposition (Schwartz, 132 Yale L.J. Forum 136, 2022):
  Settlements, verdicts, and litigation discovery create an evidentiary record of
  municipal liability.  When the agency does not translate that record into
  operational review, the litigation exposure represents deliberate indifference
  to a known pattern under Monell v. Department of Social Services (436 U.S. 658).
  Qualified immunity migrating into the Monell analysis (treating QI as a shield
  for the entity) is the structural mechanism that suppresses this accountability.

Rule groups:

  A. Backdoor municipal immunity             (rules 1-4)
     Schwartz, 132 Yale L.J. Forum 136 -- entity-level immunity created by
     officer-level QI grants applied to Monell analysis.

  B. QI migration into Monell               (rules 5-8)
     Qualified immunity reasoning applied where municipal liability is at issue;
     Owen v. City of Independence (445 U.S. 622) citation-absence marker.

  C. Post-settlement IA absence             (rules 9-12)
     Civil rights settlements resolved without internal affairs investigation
     or policy review following the predicate complaint.

  D. Post-verdict policy absence            (rules 13-15)
     Civil rights verdicts without subsequent policy review or operational
     change documentation.

  E. Discovery used-and-discarded          (rules 16-18)
     Litigation discovery surfaces information about the agency's practices;
     no operational review or policy change follows.

Rule prefix: l12:litigation-response-{pattern}
Severity: critical -- QI migration into Monell; discovery used-and-discarded
          high     -- backdoor municipal immunity; post-settlement IA absence
          medium   -- post-verdict policy gap; continued deployment post-finding

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Backdoor municipal immunity
# ---------------------------------------------------------------------------

_SETTLEMENT_RE = re.compile(
    r"\b(?:settlement|settled|resolv(?:ed|ing)\s+(?:the\s+)?(?:civil\s+)?(?:rights\s+)?claim|"
    r"consent\s+decree|agreed\s+judgment|stipulated\s+judgment|"
    r"civil\s+rights\s+payout|§\s*1983\s+settlement)\b",
    re.IGNORECASE,
)

_IMMUNITY_LANGUAGE_RE = re.compile(
    r"\b(?:qualified\s+immunity|QI\s+(?:protection|defense|grant|shield)|"
    r"immunity\s+from\s+suit|immune\s+from\s+(?:liability|suit|damages)|"
    r"(?:was|is|are|were|acted)\s+immune\b|"
    r"good\s+faith\s+immunity|officer\s+immunity)\b",
    re.IGNORECASE,
)

_MONELL_RE = re.compile(
    r"\b(?:monell|municipal\s+liability|policy\s+or\s+custom|"
    r"custom\s+or\s+practice|deliberate\s+indifference|"
    r"failure\s+to\s+train|failure\s+to\s+supervise|"
    r"436\s+U\.?S\.?\s+658)\b",
    re.IGNORECASE,
)

_OWEN_RE = re.compile(
    r"\b(?:owen\s+v\.?\s+city\s+of\s+independence|445\s+U\.?S\.?\s+622|"
    r"owen\s+city\s+independence)\b",
    re.IGNORECASE,
)

_ENTITY_LIABILITY_RE = re.compile(
    r"\b(?:city\s+(?:is\s+)?liable|county\s+(?:is\s+)?liable|"
    r"municipal(?:ity)?\s+(?:is\s+)?liable|agency\s+(?:is\s+)?liable|"
    r"entity\s+(?:is\s+)?liable|governmental\s+entity\s+liable|"
    r"respondeat\s+superior|§\s*1983\s+(?:claim|liability))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: QI migration into Monell
# ---------------------------------------------------------------------------

_QI_GRANT_RE = re.compile(
    r"\b(?:qualified\s+immunity\s+(?:was\s+)?(?:granted|applied|upheld|conferred)|"
    r"(?:granted|applied|upheld|conferred)\s+qualified\s+immunity|"
    r"officer\s+entitled\s+to\s+qualified\s+immunity|"
    r"immunity\s+(?:was\s+)?(?:granted|applied)\s+to\s+(?:the\s+)?officer|"
    r"clearly\s+established\s+law|reasonably\s+(?:mistaken|believed))\b",
    re.IGNORECASE,
)

_MONELL_CLAIM_RE = re.compile(
    r"\b(?:monell\s+claim|§\s*1983\s+(?:monell|municipal|entity)|"
    r"entity\s+liability\s+(?:claim|theory|argument)|"
    r"municipal\s+liability\s+(?:claim|theory|argument)|"
    r"pattern\s+(?:or\s+)?practice\s+claim)\b",
    re.IGNORECASE,
)

_ASKINS_RE = re.compile(
    r"\b(?:askins\s+v\.?\s+doe|askins\s+v\.?\s+u\.?s\.?|"
    r"monell\s+(?:is\s+)?independent\s+(?:of|from)\s+(?:the\s+)?officer|"
    r"entity\s+liability\s+independent)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Post-settlement IA absence
# ---------------------------------------------------------------------------

_IA_REFERRAL_RE = re.compile(
    r"\b(?:internal\s+affairs?|IA\s+(?:investigation|referral|review|case|complaint)|"
    r"professional\s+standards?|officer\s+complaint\s+(?:file|investigation)|"
    r"personnel\s+complaint|citizen\s+complaint\s+(?:filed|investigated|sustained))\b",
    re.IGNORECASE,
)

_POLICY_REVIEW_RE = re.compile(
    r"\b(?:policy\s+(?:review|revision|update|amendment|change)|"
    r"policy\s+(?:was\s+)?(?:revised?|updated?|amended?|changed?)|"
    r"revised?\s+(?:\w+\s+){0,3}policy|"
    r"updated?\s+(?:\w+\s+){0,3}(?:policy|procedure|training)|"
    r"training\s+(?:protocols?\s+)?(?:was\s+)?(?:revised?|updated?|amended?)|"
    r"policy\s+and\s+procedure\s+(?:review|update|change))\b",
    re.IGNORECASE,
)

_CIVIL_RIGHTS_CLAIM_RE = re.compile(
    r"\b(?:§\s*1983|section\s+1983|civil\s+rights\s+(?:suit|claim|action|complaint|case)|"
    r"excessive\s+force\s+(?:claim|suit|case)|fourth\s+amendment\s+claim|"
    r"fourteenth\s+amendment\s+claim|constitutional\s+(?:violation|claim|tort))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Post-verdict policy absence
# ---------------------------------------------------------------------------

_VERDICT_RE = re.compile(
    r"\b(?:jury\s+verdict|jury\s+award|damages\s+award(?:ed)?|"
    r"(?:returned|entered|rendered)\s+a\s+verdict|"
    r"verdict\s+for\s+(?:the\s+)?plaintiff|"
    r"judgment\s+for\s+(?:the\s+)?plaintiff|court\s+(?:found|held)\s+(?:that\s+)?(?:the\s+)?(?:city|county|agency)|"
    r"civil\s+rights\s+verdict|§\s*1983\s+verdict)\b",
    re.IGNORECASE,
)

_OPERATIONAL_CHANGE_RE = re.compile(
    r"\b(?:policy\s+(?:was\s+)?(?:changed|revised?|updated?|amended?|adopted?)|"
    r"revised?\s+(?:\w+\s+){0,3}policy|"
    r"updated?\s+(?:\w+\s+){0,3}(?:policy|procedure|training)|"
    r"training\s+(?:protocols?\s+)?(?:was\s+)?(?:updated?|revised?|conducted?|completed?)|"
    r"officer\s+(?:was\s+)?(?:disciplined|terminated|suspended|retrained)|"
    r"procedure\s+(?:was\s+)?(?:changed|revised?|updated?|adopted?))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Discovery used-and-discarded
# ---------------------------------------------------------------------------

_DISCOVERY_RE = re.compile(
    r"\b(?:in\s+(?:discovery|litigation\s+discovery)|through\s+discovery|"
    r"deposition\s+(?:testimony|evidence)|interrogatory\s+(?:response|answer)|"
    r"document\s+production\s+(?:in\s+)?(?:the\s+)?(?:case|litigation)|"
    r"produced\s+in\s+(?:discovery|the\s+litigation)|"
    r"subpoena(?:ed)?\s+(?:records?|documents?|emails?))\b",
    re.IGNORECASE,
)

_PRACTICE_ADMISSION_RE = re.compile(
    r"\b(?:admitted\s+(?:that\s+)?(?:the\s+)?(?:agency|city|county|department|officer)|"
    r"acknowledged\s+(?:the\s+)?(?:practice|policy|procedure|pattern)|"
    r"conceded\s+(?:that\s+)?(?:the\s+)?(?:policy|practice|procedure)|"
    r"stipulated\s+(?:that\s+)?(?:the\s+)?(?:policy|practice))\b",
    re.IGNORECASE,
)

_CONTINUED_PRACTICE_RE = re.compile(
    r"\b(?:continues?\s+to\s+(?:use|deploy|employ|practice|operate)|"
    r"(?:policy|practice|procedure)\s+remains?\s+in\s+(?:place|effect|use)|"
    r"no\s+(?:change|modification|revision)\s+(?:has\s+been\s+made|was\s+made)|"
    r"unchanged\s+(?:policy|practice|procedure))\b",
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
        "id": f"legal:l12:litigation_response:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l12_litigation_response",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Backdoor municipal immunity
# ---------------------------------------------------------------------------


def _check_backdoor_municipal_immunity(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_settlement = bool(_SETTLEMENT_RE.search(text))
    has_monell = bool(_MONELL_RE.search(text))
    has_entity_liability = bool(_ENTITY_LIABILITY_RE.search(text))

    if (has_settlement or has_entity_liability) and _IMMUNITY_LANGUAGE_RE.search(text):
        results.append(
            _make_finding(
                "immunity-language-in-settlement-context",
                "Qualified immunity or officer immunity language appears alongside civil rights settlement "
                "or entity liability language (backdoor municipal immunity indicator)",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "A",
                    "detail": (
                        "Schwartz identifies 'backdoor municipal immunity' as the pattern where officer-level "
                        "QI reasoning is imported into the entity liability analysis, shielding the municipal "
                        "defendant from accountability for a known pattern; "
                        "see Schwartz, 132 Yale L.J. Forum 136 (2022)"
                    ),
                },
            )
        )

    if has_monell and _IMMUNITY_LANGUAGE_RE.search(text) and not _OWEN_RE.search(text):
        results.append(
            _make_finding(
                "monell-without-owen-citation",
                "Monell claim discussed with immunity language present but no citation to Owen v. City of "
                "Independence (445 U.S. 622), which held municipalities have no immunity from damages liability",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "A",
                    "statute": "Owen v. City of Independence, 445 U.S. 622 (1980)",
                    "detail": (
                        "Owen established that municipalities, unlike officers, have no good-faith immunity "
                        "defense under § 1983; absence of Owen citation in a Monell-plus-immunity document "
                        "suggests the Owen limitation on entity immunity was not evaluated"
                    ),
                },
            )
        )

    if has_settlement and not has_monell and not _POLICY_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "settlement-without-monell-or-policy-review",
                "Civil rights settlement resolved without reference to Monell analysis or policy review "
                "(liability-without-accountability pattern)",
                "medium",
                {
                    "schwartz_element": 2,
                    "pattern_group": "A",
                    "detail": (
                        "A civil rights settlement without Monell analysis or policy review "
                        "resolves the financial liability but leaves the underlying municipal practice "
                        "unchanged; Schwartz identifies this as the structural mechanism by which "
                        "repeated civil rights payouts become 'the cost of doing business'"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: QI migration into Monell
# ---------------------------------------------------------------------------


def _check_qi_migration(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_qi_grant = bool(_QI_GRANT_RE.search(text))
    has_monell_claim = bool(_MONELL_CLAIM_RE.search(text))

    if has_qi_grant and has_monell_claim:
        results.append(
            _make_finding(
                "qi-grant-co-present-with-monell-claim",
                "Qualified immunity grant language appears in a document that also contains a Monell / "
                "entity-liability claim (QI migration into Monell analysis indicator)",
                "critical",
                {
                    "schwartz_element": 2,
                    "pattern_group": "B",
                    "detail": (
                        "Schwartz (Qualified Immunity's Boldest Lie) identifies QI migration as the most "
                        "consequential doctrinal distortion in Section 1983 litigation: officer QI grants "
                        "are routinely applied to dismiss co-pending Monell claims despite Monell's "
                        "independence from officer-level immunity; "
                        "see Owen v. City of Independence, 445 U.S. 622 (1980)"
                    ),
                },
            )
        )

    if has_qi_grant and has_monell_claim and not _ASKINS_RE.search(text):
        results.append(
            _make_finding(
                "qi-monell-no-independence-citation",
                "QI grant and Monell claim co-present but no citation establishing Monell independence "
                "from officer immunity (Askins v. Doe or equivalent)",
                "critical",
                {
                    "schwartz_element": 2,
                    "pattern_group": "B",
                    "detail": (
                        "Without a citation establishing that Monell liability is independent of officer QI, "
                        "the document does not reflect the Owen / Monell structural framework; "
                        "this is the analytical gap that backdoor municipal immunity exploits"
                    ),
                },
            )
        )

    if (
        has_monell_claim
        and _IMMUNITY_LANGUAGE_RE.search(text)
        and not _OWEN_RE.search(text)
    ):
        results.append(
            _make_finding(
                "entity-claim-immunity-no-owen",
                "Municipal liability claim with immunity language but no Owen v. City of Independence citation",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "B",
                    "statute": "Owen v. City of Independence, 445 U.S. 622 (1980)",
                    "detail": (
                        "Owen is the dispositive authority on the absence of entity immunity; "
                        "its absence from a document discussing both Monell claims and immunity "
                        "is a Schwartz-identified citation gap in the Element Two analysis chain"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Post-settlement IA absence
# ---------------------------------------------------------------------------


def _check_post_settlement_ia_absence(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_settlement = bool(_SETTLEMENT_RE.search(text))
    has_civil_rights = bool(_CIVIL_RIGHTS_CLAIM_RE.search(text))

    if not (has_settlement and has_civil_rights):
        return results

    if not _IA_REFERRAL_RE.search(text):
        results.append(
            _make_finding(
                "settlement-no-ia-referral",
                "Civil rights settlement resolved without internal affairs referral or investigation "
                "(Schwartz Element 2: failure to investigate following known civil liability)",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "C",
                    "detail": (
                        "Schwartz documents that the majority of civil rights settlements in his data set "
                        "are resolved without any IA investigation of the predicate officer conduct; "
                        "this is the core failure mechanism in Monell Element Two -- "
                        "the litigation record is not translated into accountability review"
                    ),
                },
            )
        )

    if not _POLICY_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "settlement-no-policy-review",
                "Civil rights settlement resolved without policy review or revision documentation",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "C",
                    "detail": (
                        "Policy review following a civil rights settlement is the operational indicator "
                        "that the agency treated the litigation result as a learning event; "
                        "its absence is a deliberate-indifference marker for Monell analysis"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Post-verdict policy absence
# ---------------------------------------------------------------------------


def _check_post_verdict_policy_absence(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not _VERDICT_RE.search(text):
        return results

    if not _OPERATIONAL_CHANGE_RE.search(text):
        results.append(
            _make_finding(
                "verdict-no-operational-change",
                "Civil rights verdict or judgment referenced without documentation of policy change, "
                "training update, or officer action",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "D",
                    "detail": (
                        "A civil rights verdict without subsequent operational change is the strongest "
                        "Monell Element Two evidentiary signal: the agency received a court finding "
                        "of constitutional violation and took no remedial operational action; "
                        "see Pembaur v. City of Cincinnati, 475 U.S. 469 (1986)"
                    ),
                },
            )
        )

    if not _IA_REFERRAL_RE.search(text):
        results.append(
            _make_finding(
                "verdict-no-ia-review",
                "Civil rights verdict without internal affairs review of predicate officer conduct",
                "medium",
                {
                    "schwartz_element": 2,
                    "pattern_group": "D",
                    "detail": (
                        "IA review following a civil rights verdict establishes the agency's operational "
                        "response to judicially confirmed constitutional violation; "
                        "its absence removes the accountability mechanism that Monell Element Two requires"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Discovery used-and-discarded
# ---------------------------------------------------------------------------


def _check_discovery_used_discarded(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not _DISCOVERY_RE.search(text):
        return results

    if _PRACTICE_ADMISSION_RE.search(text) and _CONTINUED_PRACTICE_RE.search(text):
        results.append(
            _make_finding(
                "discovery-admission-continued-practice",
                "Document reflects admission of practice or policy through discovery while also "
                "referencing continued use of the same practice (discovery used-and-discarded pattern)",
                "critical",
                {
                    "schwartz_element": 2,
                    "pattern_group": "E",
                    "detail": (
                        "Schwartz (Monell's Untapped Potential) identifies the 'discovery used-and-discarded' "
                        "pattern as one of the most underutilized Monell substrates: information surfaced "
                        "during litigation discovery about agency practices that produced no operational review "
                        "is itself evidence of deliberate indifference under Monell Element Two"
                    ),
                },
            )
        )

    if _PRACTICE_ADMISSION_RE.search(text) and not _POLICY_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "discovery-admission-no-policy-review",
                "Discovery produces admission or acknowledgment of agency practice without subsequent "
                "policy review or operational response",
                "high",
                {
                    "schwartz_element": 2,
                    "pattern_group": "E",
                    "detail": (
                        "An agency admission of practice without policy review following that admission "
                        "is the structural definition of deliberate indifference in Monell analysis -- "
                        "the agency knew (via its own admission) and did nothing"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Run L-12 Litigation Response detection on a single document."""
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_backdoor_municipal_immunity(text))
    findings.extend(_check_qi_migration(text))
    findings.extend(_check_post_settlement_ia_absence(text))
    findings.extend(_check_post_verdict_policy_absence(text))
    findings.extend(_check_discovery_used_discarded(text))

    return findings
