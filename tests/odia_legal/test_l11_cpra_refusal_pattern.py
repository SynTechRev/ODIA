"""Tests for L-11 CPRA Refusal Pattern detector."""

from __future__ import annotations

from odia_legal.detectors.l11_cpra_refusal_pattern import detect


def _doc(text: str) -> dict:
    return {"text": text}


# ---------------------------------------------------------------------------
# Group A: Alert governance inconsistency
# ---------------------------------------------------------------------------


def test_alert_no_corrective_action_critical():
    doc = _doc(
        "Per Alert #451, officers must follow updated detention protocols. "
        "No further action has been documented."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("alert-governance-no-corrective-action" in i for i in ids)
    critical = [
        f for f in findings if "alert-governance-no-corrective-action" in f["id"]
    ]
    assert critical[0]["severity"] == "critical"


def test_alert_with_corrective_action_no_critical():
    doc = _doc(
        "Alert #451 was issued. Corrective action was completed and policy update "
        "was adopted in January 2026."
    )
    findings = detect(doc)
    assert not any("no-corrective-action" in f["id"] for f in findings)


def test_alert_no_training_record_medium():
    doc = _doc(
        "Governance alert issued for surveillance technology use. "
        "Policy update pending review."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("no-training-record" in i for i in ids)
    medium = [f for f in findings if "no-training-record" in f["id"]]
    assert medium[0]["severity"] == "medium"


def test_no_alert_ref_no_group_a_findings():
    doc = _doc("Annual budget presentation to the city council was approved.")
    findings = detect(doc)
    group_a = [f for f in findings if f["details"].get("pattern_group") == "A"]
    assert not group_a


# ---------------------------------------------------------------------------
# Group B: Subpoena insulation
# ---------------------------------------------------------------------------


def test_subpoena_no_ia_review_high():
    doc = _doc(
        "Records were produced pursuant to subpoena. All requests were routed "
        "through the Office of the Chief."
    )
    findings = detect(doc)
    high = [
        f
        for f in findings
        if "subpoena-insulated-from-ia" in f["id"] and f["severity"] == "high"
    ]
    assert high


def test_subpoena_with_ia_no_insulation_finding():
    doc = _doc(
        "Subpoena production coordinated with Internal Affairs for review. "
        "IA referral completed before production."
    )
    findings = detect(doc)
    assert not any("subpoena-insulated-from-ia" in f["id"] for f in findings)


def test_subpoena_blanket_routing_no_ia_high():
    doc = _doc(
        "All such requests shall be routed through the Captain. "
        "Records were produced in response to a subpoena."
    )
    findings = detect(doc)
    assert any("subpoena-blanket-routing" in f["id"] for f in findings)


def test_subpoena_no_legal_basis_medium():
    doc = _doc(
        "Records were produced in response to a court-ordered subpoena. "
        "Internal affairs was notified."
    )
    findings = detect(doc)
    no_basis = [f for f in findings if "subpoena-no-legal-basis" in f["id"]]
    assert no_basis
    assert no_basis[0]["severity"] == "medium"


def test_subpoena_with_legal_basis_no_no_basis_finding():
    doc = _doc(
        "Subpoena production completed pursuant to Government Code 7923.000. "
        "IA referral completed. Legal basis confirmed."
    )
    findings = detect(doc)
    assert not any("subpoena-no-legal-basis" in f["id"] for f in findings)


# ---------------------------------------------------------------------------
# Group C: Outside-counsel defensive posture
# ---------------------------------------------------------------------------


def test_outside_counsel_cpra_deflection_medium():
    doc = _doc(
        "The California Public Records Act request has been forwarded to outside counsel "
        "for response. Retained counsel will review."
    )
    findings = detect(doc)
    deflect = [f for f in findings if "outside-counsel-cpra-deflection" in f["id"]]
    assert deflect
    assert deflect[0]["severity"] == "medium"


def test_counsel_interposed_finding():
    doc = _doc(
        "Per CPRA request, city attorney response was provided. "
        "Outside counsel reviewed all responsive records."
    )
    findings = detect(doc)
    assert any("counsel-interposed" in f["id"] for f in findings)


def test_cpra_direct_records_custodian_no_counsel_finding():
    doc = _doc(
        "The records custodian has responded to the CPRA request. "
        "Responsive documents are attached."
    )
    findings = detect(doc)
    group_c = [f for f in findings if f["details"].get("pattern_group") == "C"]
    assert not group_c


def test_no_cpra_context_no_group_c():
    doc = _doc(
        "Outside counsel has reviewed the litigation hold. All contract matters are on track."
    )
    findings = detect(doc)
    group_c = [f for f in findings if f["details"].get("pattern_group") == "C"]
    assert not group_c


# ---------------------------------------------------------------------------
# Group D: Production gap
# ---------------------------------------------------------------------------


def test_no_records_vendor_contradiction_high():
    doc = _doc(
        "No responsive records were located. The department reviewed all vendor contracts "
        "and purchase orders but found nothing responsive."
    )
    findings = detect(doc)
    gap = [f for f in findings if "vendor-contradiction" in f["id"]]
    assert gap
    assert gap[0]["severity"] == "high"


def test_no_records_program_contradiction_high():
    doc = _doc(
        "No documents exist responsive to the request. The ALPR deployment program "
        "records were searched."
    )
    findings = detect(doc)
    gap = [f for f in findings if "program-contradiction" in f["id"]]
    assert gap
    assert gap[0]["severity"] == "high"


def test_scope_narrowing_without_citation_medium():
    doc = _doc(
        "We limited our search to records from the last 30 days. No responsive records "
        "were located in that period."
    )
    findings = detect(doc)
    narrow = [f for f in findings if "scope-unexplained-narrowing" in f["id"]]
    assert narrow
    assert narrow[0]["severity"] == "medium"


def test_no_records_no_contextual_contradiction_no_group_d():
    doc = _doc(
        "No responsive records were found. The request covered only general correspondence "
        "with no identifiable technology or expenditure reference."
    )
    findings = detect(doc)
    group_d = [f for f in findings if f["details"].get("pattern_group") == "D"]
    assert not group_d


# ---------------------------------------------------------------------------
# Group E: Pretextual exemption invocation
# ---------------------------------------------------------------------------


def test_personnel_exemption_on_financial_records_high():
    doc = _doc(
        "Records are exempt under Penal Code 832.7. These vendor invoices and "
        "expenditure records concern officer personnel information."
    )
    findings = detect(doc)
    pretext = [f for f in findings if "personnel-exemption-non-personnel" in f["id"]]
    assert pretext
    assert pretext[0]["severity"] == "high"


def test_deliberative_exemption_post_final_decision_high():
    doc = _doc(
        "Records withheld as attorney work product and deliberative process. "
        "The board vote to adopt the policy was recorded in public minutes."
    )
    findings = detect(doc)
    delib = [f for f in findings if "deliberative-process-post-decision" in f["id"]]
    assert delib
    assert delib[0]["severity"] == "high"


def test_le_investigation_exemption_post_closure_high():
    doc = _doc(
        "Records remain exempt under Government Code 7923.600 as an ongoing "
        "law enforcement investigation. The case was closed without further action."
    )
    findings = detect(doc)
    le = [f for f in findings if "le-investigation-exemption-post-closure" in f["id"]]
    assert le
    assert le[0]["severity"] == "high"


def test_privacy_exemption_public_contract_medium():
    doc = _doc(
        "Records withheld due to personal privacy interests. This public contract "
        "was funded with public funds and subject to public bid requirements."
    )
    findings = detect(doc)
    priv = [f for f in findings if "privacy-exemption-public-contract" in f["id"]]
    assert priv
    assert priv[0]["severity"] == "medium"


def test_personnel_exemption_on_actual_personnel_no_pretext_finding():
    doc = _doc(
        "Records are exempt under Penal Code 832.7. These are personnel complaints "
        "filed against an officer."
    )
    findings = detect(doc)
    assert not any("personnel-exemption-non-personnel" in f["id"] for f in findings)


# ---------------------------------------------------------------------------
# Empty / no-match
# ---------------------------------------------------------------------------


def test_empty_doc_returns_empty():
    assert detect({"text": ""}) == []
    assert detect({}) == []


def test_irrelevant_doc_returns_empty():
    doc = _doc("The water district approved its annual rate increase.")
    assert detect(doc) == []


# ---------------------------------------------------------------------------
# Finding contract
# ---------------------------------------------------------------------------


def test_finding_contract_fields():
    doc = _doc(
        "Alert #451 was issued. No corrective action documented. "
        "No responsive records were found. The vendor contract was searched."
    )
    findings = detect(doc)
    assert findings, "Expected at least one finding for contract verification"
    for f in findings:
        assert f["id"].startswith("legal:l11:")
        assert f["severity"] in ("low", "medium", "high", "critical")
        assert f["layer"] == "l11_cpra_refusal_pattern"
        assert "schwartz_element" in f["details"]
        assert f["details"]["schwartz_element"] == 1
        assert "pattern_group" in f["details"]
        assert "detail" in f["details"]
