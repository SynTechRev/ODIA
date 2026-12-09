"""Tests for L-12 Litigation Response vs Operational Review detector."""

from __future__ import annotations

from odia_legal.detectors.l12_litigation_response import detect


def _doc(text: str) -> dict:
    return {"text": text}


# ---------------------------------------------------------------------------
# Group A: Backdoor municipal immunity
# ---------------------------------------------------------------------------


def test_immunity_in_settlement_context_high():
    doc = _doc(
        "The civil rights claims were resolved through settlement. "
        "The officer was entitled to qualified immunity and was not disciplined."
    )
    findings = detect(doc)
    ids = [f["id"] for f in findings]
    assert any("immunity-language-in-settlement" in i for i in ids)
    hit = [f for f in findings if "immunity-language-in-settlement" in f["id"]]
    assert hit[0]["severity"] == "high"


def test_monell_without_owen_high():
    doc = _doc(
        "The city argues that the qualified immunity grant to the officer forecloses "
        "the Monell municipal liability claim."
    )
    findings = detect(doc)
    assert any("monell-without-owen" in f["id"] for f in findings)


def test_monell_with_owen_no_missing_citation_finding():
    doc = _doc(
        "Owen v. City of Independence, 445 U.S. 622, held that municipalities have no "
        "good-faith immunity. The Monell claim proceeds independently of qualified immunity."
    )
    findings = detect(doc)
    assert not any("monell-without-owen" in f["id"] for f in findings)


def test_settlement_without_monell_or_policy_medium():
    doc = _doc(
        "The § 1983 civil rights claim was resolved by settlement for $125,000. "
        "No admission of liability was made."
    )
    findings = detect(doc)
    assert any("settlement-without-monell-or-policy" in f["id"] for f in findings)
    hit = [f for f in findings if "settlement-without-monell-or-policy" in f["id"]]
    assert hit[0]["severity"] == "medium"


# ---------------------------------------------------------------------------
# Group B: QI migration into Monell
# ---------------------------------------------------------------------------


def test_qi_grant_co_present_with_monell_critical():
    doc = _doc(
        "The court granted qualified immunity to the officer on the excessive force claim. "
        "The plaintiff's Monell municipal liability claim was also dismissed."
    )
    findings = detect(doc)
    qi_monell = [f for f in findings if "qi-grant-co-present-with-monell" in f["id"]]
    assert qi_monell
    assert qi_monell[0]["severity"] == "critical"


def test_qi_monell_no_independence_citation_critical():
    doc = _doc(
        "Qualified immunity was granted. The § 1983 Monell entity liability claim failed "
        "because the officer's immunity precludes municipal liability in this circuit."
    )
    findings = detect(doc)
    no_ind = [f for f in findings if "qi-monell-no-independence-citation" in f["id"]]
    assert no_ind
    assert no_ind[0]["severity"] == "critical"


def test_entity_claim_immunity_no_owen_high():
    doc = _doc(
        "The city's municipal liability claim under § 1983 is barred because "
        "the officer acted in good faith and was immune."
    )
    findings = detect(doc)
    assert any("entity-claim-immunity-no-owen" in f["id"] for f in findings)


def test_qi_grant_no_monell_no_migration_finding():
    doc = _doc(
        "The court granted qualified immunity to the officer on the Fourth Amendment claim. "
        "Only officer-level liability was at issue in this proceeding."
    )
    findings = detect(doc)
    assert not any("qi-grant-co-present-with-monell" in f["id"] for f in findings)


# ---------------------------------------------------------------------------
# Group C: Post-settlement IA absence
# ---------------------------------------------------------------------------


def test_settlement_no_ia_referral_high():
    doc = _doc(
        "The § 1983 civil rights excessive force claim was settled. "
        "The settlement resolved all claims without admission of liability."
    )
    findings = detect(doc)
    ia = [f for f in findings if "settlement-no-ia-referral" in f["id"]]
    assert ia
    assert ia[0]["severity"] == "high"


def test_settlement_no_policy_review_high():
    doc = _doc(
        "The civil rights suit was resolved by settlement. "
        "The department acknowledged no wrongdoing."
    )
    findings = detect(doc)
    pr = [f for f in findings if "settlement-no-policy-review" in f["id"]]
    assert pr
    assert pr[0]["severity"] == "high"


def test_settlement_with_ia_and_policy_review_no_group_c():
    doc = _doc(
        "The § 1983 civil rights claim was settled. Internal affairs investigated the predicate "
        "conduct and policy was revised to address the identified gap."
    )
    findings = detect(doc)
    group_c = [f for f in findings if f["details"].get("pattern_group") == "C"]
    assert not group_c


def test_no_civil_rights_no_group_c():
    doc = _doc(
        "The contract dispute was settled for $50,000 with no admission of liability."
    )
    findings = detect(doc)
    group_c = [f for f in findings if f["details"].get("pattern_group") == "C"]
    assert not group_c


# ---------------------------------------------------------------------------
# Group D: Post-verdict policy absence
# ---------------------------------------------------------------------------


def test_verdict_no_operational_change_high():
    doc = _doc(
        "The jury returned a verdict for the plaintiff and awarded $200,000 in damages. "
        "The department has not issued any statement on the judgment."
    )
    findings = detect(doc)
    no_change = [f for f in findings if "verdict-no-operational-change" in f["id"]]
    assert no_change
    assert no_change[0]["severity"] == "high"


def test_verdict_no_ia_review_medium():
    doc = _doc(
        "Judgment for plaintiff on the excessive force claim. The city paid the award."
    )
    findings = detect(doc)
    no_ia = [f for f in findings if "verdict-no-ia-review" in f["id"]]
    assert no_ia
    assert no_ia[0]["severity"] == "medium"


def test_verdict_with_operational_change_no_group_d():
    doc = _doc(
        "Following the jury verdict, the department revised its use-of-force policy "
        "and updated officer training protocols."
    )
    findings = detect(doc)
    no_change = [f for f in findings if "verdict-no-operational-change" in f["id"]]
    assert not no_change


# ---------------------------------------------------------------------------
# Group E: Discovery used-and-discarded
# ---------------------------------------------------------------------------


def test_discovery_admission_continued_practice_critical():
    doc = _doc(
        "In discovery the department acknowledged the practice of conducting unrecorded "
        "field interviews. The department continues to use this practice department-wide."
    )
    findings = detect(doc)
    gap = [f for f in findings if "discovery-admission-continued-practice" in f["id"]]
    assert gap
    assert gap[0]["severity"] == "critical"


def test_discovery_admission_no_policy_review_high():
    doc = _doc(
        "Through discovery the city conceded that the procedure did not comply with the "
        "statutory retention requirement. No corrective action was taken."
    )
    findings = detect(doc)
    no_pr = [f for f in findings if "discovery-admission-no-policy-review" in f["id"]]
    assert no_pr
    assert no_pr[0]["severity"] == "high"


def test_discovery_no_admission_no_group_e():
    doc = _doc(
        "Records were produced in discovery. No admission of practice was made "
        "and all procedures were revised after the case closed."
    )
    findings = detect(doc)
    group_e = [f for f in findings if f["details"].get("pattern_group") == "E"]
    assert not group_e


# ---------------------------------------------------------------------------
# Empty / no-match
# ---------------------------------------------------------------------------


def test_empty_doc_returns_empty():
    assert detect({"text": ""}) == []
    assert detect({}) == []


def test_irrelevant_doc_returns_empty():
    assert (
        detect(_doc("The water district presented its annual financial audit.")) == []
    )


# ---------------------------------------------------------------------------
# Finding contract
# ---------------------------------------------------------------------------


def test_finding_contract_fields():
    doc = _doc(
        "Qualified immunity was granted to the officer. "
        "The § 1983 Monell municipal liability claim also failed. "
        "The civil rights settlement required no policy review or IA referral."
    )
    findings = detect(doc)
    assert findings, "Expected at least one finding for contract verification"
    for f in findings:
        assert f["id"].startswith("legal:l12:")
        assert f["severity"] in ("low", "medium", "high", "critical")
        assert f["layer"] == "l12_litigation_response"
        assert "schwartz_element" in f["details"]
        assert f["details"]["schwartz_element"] == 2
        assert "pattern_group" in f["details"]
        assert "detail" in f["details"]
