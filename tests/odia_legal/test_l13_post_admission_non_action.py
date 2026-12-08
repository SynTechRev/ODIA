"""Tests for L-13 Post-Admission Non-Action detector."""

from __future__ import annotations

from odia_legal.detectors.l13_post_admission_non_action import detect


def _doc(text: str) -> dict:
    return {"text": text}


# ---------------------------------------------------------------------------
# Group A: Admission on record
# ---------------------------------------------------------------------------


def test_formal_admission_no_remediation_high():
    doc = _doc(
        "The city's responses to requests for admission confirmed that the practice "
        "was in use across all patrol units. "
        "The department stipulated to the facts showing the program operated without "
        "written policy oversight."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("admission-no-remediation" in i for i in ids)
    hit = [f for f in findings if "admission-no-remediation" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_acknowledgment_no_operational_response_high():
    doc = _doc(
        "The agency acknowledged the practice of conducting searches without documented "
        "authorization. "
        "The department accepted the finding from the oversight audit that its procedures "
        "were inadequate."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("acknowledgment-no-operational-response" in i for i in ids)
    hit = [f for f in findings if "acknowledgment-no-operational-response" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_admission_procedurally_framed_medium():
    doc = _doc(
        "The officer's deposition testimony confirmed the standard practice was in use "
        "across all patrol divisions. "
        "This stipulation is for purposes of this case only and is not an admission of "
        "liability."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("admission-procedurally-framed-only" in i for i in ids)
    hit = [f for f in findings if "admission-procedurally-framed-only" in f["id"]]
    assert hit[0]["severity"] == "medium"


def test_acknowledgment_with_remediation_no_group_a():
    doc = _doc(
        "In deposition proceedings, the city acknowledged the practice was in use. "
        "Following the deposition, the policy was revised and corrective action was "
        "implemented to address the identified gap."
    )
    findings = detect(doc)
    group_a = [f for f in findings if f["details"].get("pattern_group") == "A"]
    assert not group_a


# ---------------------------------------------------------------------------
# Group B: Committed-but-not-executed
# ---------------------------------------------------------------------------


def test_policy_review_committed_not_executed_high():
    doc = _doc(
        "The department committed to reviewing the policy on data retention following "
        "the internal audit report. "
        "The policy review is pending departmental approval and has not been finalized."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("policy-review-committed-not-executed" in i for i in ids)
    hit = [f for f in findings if "policy-review-committed-not-executed" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_training_committed_not_delivered_high():
    doc = _doc(
        "The agency will conduct additional training for all patrol officers on the "
        "revised protocol. "
        "Officer training is scheduled for the upcoming quarter but has not taken place."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("training-committed-not-delivered" in i for i in ids)
    hit = [f for f in findings if "training-committed-not-delivered" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_operational_change_committed_not_implemented_critical():
    doc = _doc(
        "The department committed to discontinuing the practice of conducting unrecorded "
        "field interviews following the inspector general review. "
        "The practice remains in place and has not been discontinued."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("operational-change-announced-not-implemented" in i for i in ids)
    hit = [
        f for f in findings if "operational-change-announced-not-implemented" in f["id"]
    ]
    assert hit[0]["severity"] == "critical"


def test_commitment_with_execution_no_group_b():
    doc = _doc(
        "The department committed to reviewing the policy on data retention. "
        "The policy was subsequently revised and training was completed for all "
        "relevant officers."
    )
    findings = detect(doc)
    group_b = [f for f in findings if f["details"].get("pattern_group") == "B"]
    assert not group_b


# ---------------------------------------------------------------------------
# Group C: Compliance addendum admission
# ---------------------------------------------------------------------------


def test_cjis_non_possession_continued_use_critical():
    doc = _doc(
        "The required CJIS Security Policy addendum is not on file for the vendor "
        "providing body-worn camera data storage. "
        "The body camera program continues to operate and transmit criminal justice "
        "information to the vendor's servers."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("cjis-addendum-non-possession-continued-use" in i for i in ids)
    hit = [
        f for f in findings if "cjis-addendum-non-possession-continued-use" in f["id"]
    ]
    assert hit[0]["severity"] == "critical"


def test_federal_compliance_gap_no_remediation_plan_high():
    doc = _doc(
        "The department is non-compliant with CJIS federal standards for criminal "
        "justice data handling. "
        "The agency has not addressed the compliance deficiency despite multiple "
        "notifications from the oversight authority."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("federal-compliance-gap-no-remediation-plan" in i for i in ids)
    hit = [
        f for f in findings if "federal-compliance-gap-no-remediation-plan" in f["id"]
    ]
    assert hit[0]["severity"] == "high"


def test_addendum_required_not_executed_high():
    doc = _doc(
        "The CJIS Security Addendum is a required federal instrument for all vendors "
        "with access to criminal justice data. "
        "The security addendum to the data services agreement has not yet been formalized."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("addendum-required-not-executed" in i for i in ids)
    hit = [f for f in findings if "addendum-required-not-executed" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_cjis_compliant_no_group_c():
    doc = _doc(
        "The department's CJIS compliance documentation is current and all standards "
        "are met for this reporting period. "
        "All CJIS certification requirements have been fulfilled for the current fiscal year."
    )
    findings = detect(doc)
    group_c = [f for f in findings if f["details"].get("pattern_group") == "C"]
    assert not group_c


# ---------------------------------------------------------------------------
# Group D: Disclosure-and-continued-use
# ---------------------------------------------------------------------------


def test_query_volume_disclosed_no_modification_high():
    doc = _doc(
        "In response to a CPRA public records request, the department produced its "
        "ALPR query log data for the period under review. "
        "The query statistics show a high volume of database lookups with no "
        "governance modification implemented following the disclosure."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("query-volume-disclosed-no-policy-modification" in i for i in ids)
    hit = [
        f
        for f in findings
        if "query-volume-disclosed-no-policy-modification" in f["id"]
    ]
    assert hit[0]["severity"] == "high"


def test_alpr_data_disclosed_continued_use_high():
    doc = _doc(
        "Records obtained through CPRA request include Flock Safety data exports and "
        "ALPR usage records for the period under review. "
        "No governance policy modification was initiated following the records release."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("alpr-data-disclosed-continued-use" in i for i in ids)
    hit = [f for f in findings if "alpr-data-disclosed-continued-use" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_surveillance_disclosure_no_governance_medium():
    doc = _doc(
        "Records were released pursuant to CPRA following the department's public "
        "records request regarding department activities. "
        "No governance response was implemented following the records release."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("surveillance-disclosure-no-governance-response" in i for i in ids)
    hit = [
        f
        for f in findings
        if "surveillance-disclosure-no-governance-response" in f["id"]
    ]
    assert hit[0]["severity"] == "medium"


def test_disclosure_with_governance_modification_no_group_d():
    doc = _doc(
        "The department produced database query statistics in response to a public "
        "records request. "
        "Following the disclosure, the usage guideline was adopted and the query limit "
        "was established for all database access requests."
    )
    findings = detect(doc)
    group_d = [f for f in findings if f["details"].get("pattern_group") == "D"]
    assert not group_d


# ---------------------------------------------------------------------------
# Group E: Known-and-continued
# ---------------------------------------------------------------------------


def test_bwc_policy_noncompliance_known_continued_critical():
    doc = _doc(
        "The department acknowledged the practice of deploying body-worn cameras "
        "without required documentation. "
        "The oversight board confirmed that the department was not in compliance with "
        "BWC policy retention standards. "
        "The body-worn camera program continues to operate without modification."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("bwc-policy-noncompliance-known-continued" in i for i in ids)
    hit = [f for f in findings if "bwc-policy-noncompliance-known-continued" in f["id"]]
    assert hit[0]["severity"] == "critical"


def test_policy_violation_documented_ongoing_high():
    doc = _doc(
        "The officer review board confirmed that the department was not in compliance "
        "with the detention records retention requirement. "
        "The detention records program has not been discontinued."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("policy-violation-documented-ongoing" in i for i in ids)
    hit = [f for f in findings if "policy-violation-documented-ongoing" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_known_noncompliance_no_remediation_plan_medium():
    doc = _doc(
        "The oversight audit recognized the non-compliance with the data governance "
        "requirement across three departments. "
        "The specific violation was identified and documented in the department's "
        "self-assessment report."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("known-noncompliance-no-remediation-plan" in i for i in ids)
    hit = [f for f in findings if "known-noncompliance-no-remediation-plan" in f["id"]]
    assert hit[0]["severity"] == "medium"


# ---------------------------------------------------------------------------
# Empty / no-match
# ---------------------------------------------------------------------------


def test_empty_doc_returns_empty():
    assert detect({"text": ""}) == []
    assert detect({}) == []


def test_irrelevant_doc_returns_empty():
    assert (
        detect(
            _doc(
                "The water district presented its annual financial audit to the governing board."
            )
        )
        == []
    )


# ---------------------------------------------------------------------------
# Finding contract
# ---------------------------------------------------------------------------


def test_finding_contract_fields():
    doc = _doc(
        "In response to a CPRA public records request, the department produced ALPR "
        "query log data. "
        "The department committed to reviewing the policy on ALPR data access. "
        "The body-worn camera program continues to operate without modification. "
        "The department confirmed that the department was not in compliance with BWC "
        "policy requirements."
    )
    findings = detect(doc)
    assert findings, "Expected at least one finding for contract verification"
    for f in findings:
        assert f["id"].startswith("legal:l13:")
        assert f["severity"] in ("low", "medium", "high", "critical")
        assert f["layer"] == "l13_post_admission_non_action"
        assert "schwartz_element" in f["details"]
        assert f["details"]["schwartz_element"] == 3
        assert "pattern_group" in f["details"]
        assert "detail" in f["details"]
