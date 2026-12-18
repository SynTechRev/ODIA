"""L-27 SB 1421 Disclosure Pattern detector.

Detects the governance asymmetry pattern of placing surveillance-related contracts,
policy adoptions, and vendor awards on a consent calendar without individual-item
deliberation, in potential violation of Brown Act action-item requirements,
AB 481 surveillance technology governance obligations, and the SB 1421 (Pen. Code
ss 832.7) mandate that peace officer records subject to public disclosure are not
concealed or obfuscated through consent-calendar placement or attachment suppression.

Alert #451 (Legistar agenda archive) is the primary corpus substrate.

  A. Calendar placement anomaly              (rules 1-3)
     Surveillance or vendor contract item placed on consent calendar
     without an individual-item staff report or deliberation record.

  B. Attachment obfuscation                  (rules 4-6)
     Hex-named, UUID-named, or non-descriptive attachment on a consent
     calendar item -- document structure prevents public identification
     of the contract or policy being adopted.

  C. Dollar threshold burial                 (rules 7-9)
     Contract award or amendment on consent calendar above the threshold
     that triggers mandatory individual agenda item under local ordinance
     or the agency's own procurement rules.

  D. Surveillance policy adoption by consent (rules 10-12)
     ALPR, BWC, facial recognition, or drone usage policy adopted via
     consent calendar without the individual vote required by AB 481
     or the agency's adopted surveillance ordinance.

  E. Vendor MSA burial                       (rules 13-15)
     Master Service Agreement or multi-year vendor contract placed on
     consent calendar; total contract value exceeds routine procurement
     limit; no individual fiscal impact analysis on record.

Rule prefix: l27:consent-calendar-{pattern}
Severity: critical -- surveillance policy adopted via consent without AB 481 vote;
                      MSA burial above city-council deliberation threshold
          high     -- hex-named attachment concealing contract identity;
                      dollar threshold violation; vendor contract burial
          medium   -- consent placement without staff report;
                      attachment obfuscation below critical threshold

Finding contract follows ODIA anomaly dict standard.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Pattern constants -- Group A: Calendar placement anomaly
# ---------------------------------------------------------------------------

_CONSENT_CALENDAR_RE = re.compile(
    r"\b(?:consent\s+calendar|consent\s+agenda|consent\s+item|"
    r"routine\s+(?:calendar|agenda|items?)|"
    r"block\s+(?:vote|approval)|"
    r"omnibus\s+(?:motion|vote|approval)|"
    r"placed?\s+on\s+consent|pulled?\s+from\s+consent)\b",
    re.IGNORECASE,
)

_SURVEILLANCE_ITEM_RE = re.compile(
    r"\b(?:ALPR|automatic\s+license\s+plate\s+reader|license\s+plate\s+reader|"
    r"body.worn\s+camera|body\s+camera|BWC|facial\s+recognition|"
    r"drone|unmanned\s+aerial|UAV|UAS|shot\s+spotter|ShotSpotter|"
    r"surveillance\s+(?:system|technology|camera|network|platform)|"
    r"real.time\s+(?:crime\s+center|intelligence|monitoring)|"
    r"Flock\s+Safety|Flock\s+Group|Axon|Motorola\s+Solutions|"
    r"predictive\s+policing|social\s+media\s+monitor)\b",
    re.IGNORECASE,
)

_INDIVIDUAL_DELIBERATION_RE = re.compile(
    r"\b(?:pulled?\s+(?:from\s+consent|for\s+discussion)|"
    r"removed?\s+from\s+consent|separate\s+(?:vote|discussion|action)|"
    r"individual\s+(?:vote|consideration|item|agenda\s+item)|"
    r"public\s+(?:hearing|comment|testimony)\s+(?:was\s+)?(?:held|conducted?|received?)|"
    r"council\s+(?:member|members?)\s+(?:pulled?|removed?|requested?\s+discussion))\b",
    re.IGNORECASE,
)

_STAFF_REPORT_RE = re.compile(
    r"\b(?:staff\s+report|administrative\s+report|background\s+report|"
    r"fiscal\s+impact\s+(?:analysis|report|statement)|"
    r"fiscal\s+note|budget\s+impact|financial\s+analysis|"
    r"department\s+(?:report|recommendation)|policy\s+analysis)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group B: Attachment obfuscation
# ---------------------------------------------------------------------------

_HEX_ATTACHMENT_RE = re.compile(
    r"\b(?:[0-9a-fA-F]{8}[-_][0-9a-fA-F]{4}[-_][0-9a-fA-F]{4}[-_][0-9a-fA-F]{4}[-_][0-9a-fA-F]{12}|"
    r"[0-9a-fA-F]{32,64}|"
    r"attachment_[0-9]+|"
    r"file_[0-9a-fA-F]{8,}|"
    r"doc_[0-9a-fA-F]{8,})\b",
    re.IGNORECASE,
)

_NON_DESCRIPTIVE_ATTACHMENT_RE = re.compile(
    r"\b(?:exhibit\s+[A-Z]\s*$|attachment\s+\d+\s*$|"
    r"(?:see\s+)?attached|attachment\s+hereto|"
    r"document\s+on\s+file|on\s+file\s+with\s+(?:the\s+)?clerk|"
    r"available\s+upon\s+request)\b",
    re.IGNORECASE,
)

_DESCRIPTIVE_CONTRACT_TITLE_RE = re.compile(
    r"\b(?:master\s+service\s+agreement\s+(?:for|with)|"
    r"professional\s+services\s+agreement\s+(?:for|with)|"
    r"contract\s+(?:for\s+services|amendment|modification)\s+(?:with|between)|"
    r"purchase\s+order\s+for|license\s+(?:agreement|renewal)\s+(?:for|with))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group C: Dollar threshold burial
# ---------------------------------------------------------------------------

_HIGH_VALUE_CONTRACT_RE = re.compile(
    r"\$\s*(?:[1-9]\d{2},\d{3}|\d{1,3}(?:,\d{3}){2,})|"
    r"\b(?:[1-9]\d{2})\s*thousand\b|\b(?:\d+)\s*million\b",
    re.IGNORECASE,
)

_COMPETITIVE_BID_WAIVER_RE = re.compile(
    r"\b(?:sole\s+source|sole\s+proprietor|single\s+source|"
    r"waiv(?:er|ing)\s+(?:of\s+)?(?:competitive\s+)?bid|"
    r"exempt(?:ion|ing)?\s+from\s+(?:competitive\s+)?bid|"
    r"piggyback|cooperative\s+purchase|intergovernmental\s+purchase|"
    r"contract\s+extension\s+without\s+(?:re.?)?bid)\b",
    re.IGNORECASE,
)

_FISCAL_REVIEW_RE = re.compile(
    r"\b(?:city\s+council\s+(?:reviewed?|approved?|deliberated?)|"
    r"board\s+(?:reviewed?|approved?|deliberated?)|"
    r"fiscal\s+committee\s+(?:reviewed?|approved?|recommended?)|"
    r"finance\s+(?:committee|department)\s+(?:reviewed?|approved?|cleared?))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group D: Surveillance policy adoption by consent
# ---------------------------------------------------------------------------

_AB481_RE = re.compile(
    r"\b(?:AB\s*481|AB-481|Assembly\s+Bill\s+481|"
    r"surveillance\s+technology\s+(?:policy|ordinance|report|use\s+policy)|"
    r"annual\s+surveillance\s+report|"
    r"surveillance\s+(?:impact\s+report|use\s+policy|acquisition\s+policy))\b",
    re.IGNORECASE,
)

_POLICY_ADOPTION_RE = re.compile(
    r"\b(?:adopt(?:ing|ion|ed?)?\s+(?:the\s+)?(?:[\w-]+\s+){0,6}(?:policy|ordinance|resolution|use\s+policy)|"
    r"approv(?:ing|al|ed?)?\s+(?:the\s+)?(?:[\w-]+\s+){0,6}(?:policy|ordinance|resolution|use\s+policy)|"
    r"ratif(?:y|ying|ication|ied?)?\s+(?:the\s+)?(?:[\w-]+\s+){0,6}(?:policy|ordinance|resolution)|"
    r"establish(?:ing|ment|ed?)?\s+(?:the\s+)?(?:[\w-]+\s+){0,6}(?:policy|ordinance|resolution|use\s+policy))\b",
    re.IGNORECASE,
)

_PUBLIC_ENGAGEMENT_RE = re.compile(
    r"\b(?:community\s+(?:input|engagement|meeting|forum|workshop)|"
    r"public\s+(?:comment\s+period|hearing\s+notice|workshop|forum)|"
    r"stakeholder\s+(?:input|engagement|review)|"
    r"sixty.day\s+(?:comment|review|notice)\s+period|"
    r"AB\s*481\s+notice\s+(?:period|requirement))\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Pattern constants -- Group E: Vendor MSA burial
# ---------------------------------------------------------------------------

_MSA_CONTRACT_RE = re.compile(
    r"\b(?:master\s+service\s+agreement|MSA|"
    r"multi.year\s+(?:contract|agreement|service|license)|"
    r"multi.?year\s+(?:term|renewal)|"
    r"long.?term\s+(?:contract|agreement|service\s+agreement)|"
    r"contract\s+term\s+of\s+(?:\d+)\s+years?|"
    r"(?:\d+).year\s+(?:contract|agreement|service\s+agreement|license))\b",
    re.IGNORECASE,
)

_AUTO_RENEWAL_RE = re.compile(
    r"\b(?:automatic\s+renewal|auto.?renew|evergreen\s+clause|"
    r"renews?\s+automatically|self.?renewing|"
    r"unless\s+(?:cancelled?|terminated?)\s+(?:in\s+advance|prior\s+to)|"
    r"notice\s+(?:to\s+)?(?:cancel|terminate|non.?renew)\s+required)\b",
    re.IGNORECASE,
)

_COMPETITIVE_PROCESS_RE = re.compile(
    r"\b(?:request\s+for\s+proposal|RFP|request\s+for\s+qualification|RFQ|"
    r"competitive\s+bid(?:ding)?|sealed\s+bid|public\s+bid|"
    r"competitive\s+procurement|open\s+competition|"
    r"vendor\s+evaluation|proposal\s+evaluation|scored\s+evaluation)\b",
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
        "id": f"legal:l27:consent_calendar_burial:{rule_id}",
        "issue": issue,
        "severity": severity,
        "layer": "l27_consent_calendar_burial",
        "details": details,
    }


# ---------------------------------------------------------------------------
# Detection logic -- Group A: Calendar placement anomaly
# ---------------------------------------------------------------------------


def _check_calendar_placement(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_consent = bool(_CONSENT_CALENDAR_RE.search(text))
    has_surveillance = bool(_SURVEILLANCE_ITEM_RE.search(text))

    if not (has_consent and has_surveillance):
        return results

    if not _INDIVIDUAL_DELIBERATION_RE.search(text):
        results.append(
            _make_finding(
                "surveillance-item-on-consent-no-deliberation",
                "Surveillance technology item placed on consent calendar without individual "
                "deliberation record (governance asymmetry pattern -- Alert #451)",
                "high",
                {
                    "governance_layer": "consent_calendar",
                    "pattern_group": "A",
                    "detail": (
                        "Surveillance technology contracts and policies placed on consent calendars "
                        "bypass the individual deliberation that Brown Act action-item requirements "
                        "and AB 481 surveillance governance obligations are designed to ensure; "
                        "the absence of a pull-from-consent or separate-vote record indicates "
                        "the item passed without public scrutiny"
                    ),
                },
            )
        )

    if not _STAFF_REPORT_RE.search(text):
        results.append(
            _make_finding(
                "consent-item-no-staff-report",
                "Surveillance-related consent calendar item without documented staff report or "
                "fiscal impact analysis",
                "medium",
                {
                    "governance_layer": "consent_calendar",
                    "pattern_group": "A",
                    "detail": (
                        "A consent calendar item involving surveillance technology that lacks a "
                        "staff report or fiscal impact analysis conceals the basis for the approval "
                        "from the public record and prevents meaningful post-hoc review of the "
                        "decision-making process"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group B: Attachment obfuscation
# ---------------------------------------------------------------------------


def _check_attachment_obfuscation(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_consent = bool(_CONSENT_CALENDAR_RE.search(text))
    has_surveillance = bool(_SURVEILLANCE_ITEM_RE.search(text))

    if not has_consent:
        return results

    if _HEX_ATTACHMENT_RE.search(text) and has_surveillance:
        results.append(
            _make_finding(
                "hex-named-attachment-surveillance-consent",
                "Hex-named or UUID-named attachment on surveillance-related consent calendar item "
                "(document identity concealed from public agenda)",
                "high",
                {
                    "governance_layer": "attachment_obfuscation",
                    "pattern_group": "B",
                    "detail": (
                        "Hex-named or UUID-named attachments on surveillance consent calendar items "
                        "prevent members of the public from identifying the contract or policy being "
                        "adopted from the publicly posted agenda; this structural obfuscation is the "
                        "Alert #451 governance asymmetry pattern in its most documentable form"
                    ),
                },
            )
        )

    if (
        _NON_DESCRIPTIVE_ATTACHMENT_RE.search(text)
        and has_surveillance
        and not _DESCRIPTIVE_CONTRACT_TITLE_RE.search(text)
    ):
        results.append(
            _make_finding(
                "non-descriptive-attachment-no-contract-title",
                "Non-descriptive attachment reference on surveillance item without contract title "
                "in agenda text",
                "medium",
                {
                    "governance_layer": "attachment_obfuscation",
                    "pattern_group": "B",
                    "detail": (
                        "An attachment reference ('see attached', 'exhibit A') without a descriptive "
                        "contract title in the agenda text fails to give the public notice of the "
                        "substance of the item being approved; combined with consent calendar placement "
                        "this removes the item from practical public scrutiny"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group C: Dollar threshold burial
# ---------------------------------------------------------------------------


def _check_dollar_threshold_burial(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_consent = bool(_CONSENT_CALENDAR_RE.search(text))
    has_high_value = bool(_HIGH_VALUE_CONTRACT_RE.search(text))

    if not (has_consent and has_high_value):
        return results

    if _COMPETITIVE_BID_WAIVER_RE.search(text) and not _FISCAL_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "sole-source-consent-no-fiscal-review",
                "High-value sole-source or bid-waiver contract on consent calendar without fiscal "
                "committee review record",
                "high",
                {
                    "governance_layer": "dollar_threshold",
                    "pattern_group": "C",
                    "detail": (
                        "Sole-source awards above deliberation thresholds placed on consent calendars "
                        "without fiscal committee review records combine two governance gap vectors: "
                        "the absence of competitive bidding removes the market check, and consent "
                        "placement removes the deliberative check; together they eliminate all "
                        "public accountability mechanisms for the expenditure"
                    ),
                },
            )
        )

    if _SURVEILLANCE_ITEM_RE.search(text) and not _FISCAL_REVIEW_RE.search(text):
        results.append(
            _make_finding(
                "high-value-surveillance-contract-no-review",
                "High-value surveillance technology contract on consent calendar without documented "
                "fiscal review or council deliberation",
                "critical",
                {
                    "governance_layer": "dollar_threshold",
                    "pattern_group": "C",
                    "detail": (
                        "A surveillance technology contract of significant dollar value adopted via "
                        "consent calendar without fiscal review documentation is the Alert #451 pattern "
                        "at critical severity: the combination of surveillance deployment, high expenditure, "
                        "and absent deliberation constitutes the maximum governance asymmetry signal"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group D: Surveillance policy adoption by consent
# ---------------------------------------------------------------------------


def _check_surveillance_policy_by_consent(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_consent = bool(_CONSENT_CALENDAR_RE.search(text))
    has_ab481 = bool(_AB481_RE.search(text))
    has_policy_adoption = bool(_POLICY_ADOPTION_RE.search(text))
    has_surveillance = bool(_SURVEILLANCE_ITEM_RE.search(text))

    if not has_consent:
        return results

    if has_ab481 and has_policy_adoption and not _PUBLIC_ENGAGEMENT_RE.search(text):
        results.append(
            _make_finding(
                "ab481-policy-adopted-consent-no-engagement",
                "AB 481 surveillance technology policy adopted via consent calendar without "
                "public engagement or sixty-day notice period record",
                "critical",
                {
                    "governance_layer": "ab481_compliance",
                    "pattern_group": "D",
                    "statute": "Gov. Code § 7923.700 (AB 481)",
                    "detail": (
                        "AB 481 requires a sixty-day public notice and engagement period before a "
                        "surveillance technology policy is adopted; adoption via consent calendar "
                        "without an engagement record violates the procedural floor established by "
                        "the statute and forecloses the community accountability mechanism the "
                        "legislature specifically designed"
                    ),
                },
            )
        )

    if has_surveillance and has_policy_adoption and not has_ab481:
        results.append(
            _make_finding(
                "surveillance-policy-consent-no-ab481-citation",
                "Surveillance technology policy adopted via consent calendar without AB 481 "
                "reference (governance frame absent from adoption record)",
                "high",
                {
                    "governance_layer": "ab481_compliance",
                    "pattern_group": "D",
                    "statute": "Gov. Code § 7923.700 (AB 481)",
                    "detail": (
                        "A surveillance technology policy adoption that does not reference AB 481 "
                        "on its face may indicate the agency treated the item as outside AB 481 scope "
                        "or failed to apply the required procedural framework; consent calendar "
                        "placement without the AB 481 governance frame removes the statutory "
                        "accountability mechanism from the public record"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Detection logic -- Group E: Vendor MSA burial
# ---------------------------------------------------------------------------


def _check_vendor_msa_burial(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    has_consent = bool(_CONSENT_CALENDAR_RE.search(text))
    has_msa = bool(_MSA_CONTRACT_RE.search(text))
    has_surveillance = bool(_SURVEILLANCE_ITEM_RE.search(text))

    if not (has_consent and has_msa):
        return results

    if _AUTO_RENEWAL_RE.search(text) and has_surveillance:
        results.append(
            _make_finding(
                "surveillance-msa-auto-renewal-consent-burial",
                "Surveillance vendor MSA with auto-renewal clause buried on consent calendar "
                "(perpetual capability commitment without deliberation)",
                "critical",
                {
                    "governance_layer": "vendor_msa",
                    "pattern_group": "E",
                    "detail": (
                        "An auto-renewing MSA for surveillance technology placed on a consent calendar "
                        "commits the agency to perpetual capability deployment without deliberative "
                        "review at each renewal point; the combination of consent burial, surveillance "
                        "scope, and auto-renewal eliminates the governance checkpoints at which the "
                        "community could exercise democratic accountability over the surveillance program"
                    ),
                },
            )
        )

    if has_surveillance and not _COMPETITIVE_PROCESS_RE.search(text):
        results.append(
            _make_finding(
                "surveillance-msa-no-competitive-process",
                "Surveillance vendor MSA on consent calendar without competitive procurement record",
                "high",
                {
                    "governance_layer": "vendor_msa",
                    "pattern_group": "E",
                    "detail": (
                        "A multi-year surveillance vendor MSA approved via consent calendar without a "
                        "documented competitive procurement process combines absence of market "
                        "accountability (no RFP/RFQ) with absence of deliberative accountability "
                        "(consent placement); both mechanisms that the public relies on for oversight "
                        "of significant surveillance expenditures are absent"
                    ),
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def detect(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Detect consent calendar burial patterns in a public agency document.

    Args:
        doc: Document dict with text in 'text', 'content', 'body', or 'raw_text'.

    Returns:
        List of anomaly findings; empty list if no burial patterns detected.
    """
    text = _get_text(doc)
    if not text:
        return []

    findings: list[dict[str, Any]] = []
    findings.extend(_check_calendar_placement(text))
    findings.extend(_check_attachment_obfuscation(text))
    findings.extend(_check_dollar_threshold_burial(text))
    findings.extend(_check_surveillance_policy_by_consent(text))
    findings.extend(_check_vendor_msa_burial(text))
    return findings
