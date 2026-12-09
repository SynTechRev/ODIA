"""Tests for L-28 Vendor Substitution Pattern detector."""

from odia_legal.detectors.l28_vendor_substitution import detect

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _doc(text: str) -> dict:
    return {"text": text}


def _ids(findings):
    return [f["id"] for f in findings]


def _has(findings, rule_id):
    return any(rule_id in f["id"] for f in findings)


def _finding_contract_ok(f):
    assert f["id"].startswith("legal:l28:")
    assert f["severity"] in {"low", "medium", "high", "critical"}
    assert f["layer"] == "l28_vendor_substitution"
    assert "governance_layer" in f["details"]
    assert "pattern_group" in f["details"]
    assert "detail" in f["details"]


# ---------------------------------------------------------------------------
# Group A: Cancellation plus capability preservation
# ---------------------------------------------------------------------------


class TestCancellationCapabilityPreserved:
    def test_flock_to_axon_critical(self):
        text = (
            "The City cancelled its Flock Safety ALPR contract effective February 2026. "
            "The Council awarded a replacement ALPR contract to Axon Enterprise for "
            "deployment of an equivalent license plate reader network."
        )
        results = detect(_doc(text))
        assert _has(results, "flock-to-axon-alpr-capability-preserved")
        f = next(
            f for f in results if "flock-to-axon-alpr-capability-preserved" in f["id"]
        )
        assert f["severity"] == "critical"
        assert "Bartholomew" in f["details"].get("statute", "")

    def test_flock_to_motorola_critical(self):
        text = (
            "Non-renewal of Flock Safety ALPR agreement. The department selected "
            "Motorola Solutions as replacement vendor, transitioning to Vigilant "
            "Solutions license plate reader system."
        )
        results = detect(_doc(text))
        assert _has(results, "flock-to-motorola-alpr-capability-preserved")
        f = next(
            f
            for f in results
            if "flock-to-motorola-alpr-capability-preserved" in f["id"]
        )
        assert f["severity"] == "critical"

    def test_generic_alpr_substitution_high(self):
        text = (
            "The contract with the ALPR vendor was terminated. The agency switched to "
            "a replacement ALPR camera network provider. License plate reader capability preserved."
        )
        results = detect(_doc(text))
        assert _has(results, "alpr-vendor-substitution-capability-preserved")
        f = next(
            f
            for f in results
            if "alpr-vendor-substitution-capability-preserved" in f["id"]
        )
        assert f["severity"] == "high"

    def test_cancellation_no_replacement_no_finding(self):
        text = (
            "The City discontinued its Flock Safety ALPR contract. "
            "No replacement ALPR system was awarded."
        )
        results = detect(_doc(text))
        assert not _has(results, "flock-to-axon-alpr-capability-preserved")
        assert not _has(results, "alpr-vendor-substitution-capability-preserved")

    def test_axon_no_cancellation_no_finding(self):
        text = (
            "The City awarded an Axon Enterprise ALPR contract for a new license plate "
            "reader network. No prior ALPR vendor was in place."
        )
        results = detect(_doc(text))
        assert not _has(results, "flock-to-axon-alpr-capability-preserved")

    def test_non_alpr_cancellation_no_finding(self):
        text = (
            "The City cancelled its Flock Safety janitorial services contract "
            "and awarded a replacement contract to a new cleaning vendor."
        )
        results = detect(_doc(text))
        assert results == []

    def test_finding_contract_group_a(self):
        text = (
            "Non-renewal of Flock Safety contract. Transition to Axon ALPR. "
            "License plate reader capability continues."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "A":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group B: Governance gap at substitution
# ---------------------------------------------------------------------------


class TestGovernanceGap:
    def test_usage_policy_not_updated_critical(self):
        text = (
            "The Flock Safety ALPR contract was cancelled and Axon ALPR was selected as "
            "replacement. The City's ALPR usage policy was not updated to reflect the new vendor."
        )
        results = detect(_doc(text))
        assert _has(results, "usage-policy-not-updated-at-substitution")
        f = next(
            f for f in results if "usage-policy-not-updated-at-substitution" in f["id"]
        )
        assert f["severity"] == "critical"
        assert "1798.90.51" in f["details"].get("statute", "")

    def test_no_usage_policy_at_substitution_high(self):
        text = (
            "Flock Safety ALPR contract terminated. Axon Enterprise awarded replacement "
            "license plate reader contract. Transition to new ALPR deployment."
        )
        results = detect(_doc(text))
        assert _has(results, "no-usage-policy-at-substitution")
        f = next(f for f in results if "no-usage-policy-at-substitution" in f["id"])
        assert f["severity"] == "high"

    def test_policy_updated_suppresses_governance_gap(self):
        text = (
            "Flock Safety ALPR contract cancelled. Axon ALPR awarded as replacement. "
            "The City revised its ALPR usage policy to name Axon as the replacement vendor."
        )
        results = detect(_doc(text))
        assert not _has(results, "usage-policy-not-updated-at-substitution")

    def test_no_replacement_no_governance_gap_findings(self):
        text = (
            "The ALPR usage policy was reviewed. No vendor contract changes are pending. "
            "Current policy governs existing deployment."
        )
        results = detect(_doc(text))
        assert not _has(results, "usage-policy-not-updated-at-substitution")
        assert not _has(results, "no-usage-policy-at-substitution")

    def test_finding_contract_group_b(self):
        text = (
            "ALPR vendor contract terminated. New license plate reader vendor selected. "
            "Replacement ALPR awarded. No data retention policy on record."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "B":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group C: Dollar escalation without policy review
# ---------------------------------------------------------------------------


class TestDollarEscalation:
    def test_escalated_contract_no_review_high(self):
        text = (
            "Flock Safety ALPR contract cancelled ($150,000). Axon Enterprise selected "
            "as replacement vendor. Expanded camera network, significantly larger contract "
            "$21,800,000 total. The expanded deployment proceeded without additional scrutiny."
        )
        results = detect(_doc(text))
        assert _has(results, "escalated-contract-no-governance-review")
        f = next(
            f for f in results if "escalated-contract-no-governance-review" in f["id"]
        )
        assert f["severity"] == "high"

    def test_governance_review_suppresses_finding(self):
        text = (
            "Flock Safety ALPR non-renewed. Axon ALPR awarded, substantially larger "
            "contract with expanded camera coverage, $5,000,000. Independent governance "
            "review conducted proportional to expanded deployment."
        )
        results = detect(_doc(text))
        assert not _has(results, "escalated-contract-no-governance-review")

    def test_no_escalation_no_finding(self):
        text = (
            "Flock Safety ALPR cancelled. Axon ALPR selected as replacement ALPR vendor. "
            "Same number of cameras, same coverage area, similar contract value."
        )
        results = detect(_doc(text))
        assert not _has(results, "escalated-contract-no-governance-review")

    def test_finding_contract_group_c(self):
        text = (
            "ALPR vendor terminated. License plate reader system replaced. Additional "
            "cameras deployed, $3,000,000 replacement contract, greater value than prior. "
            "No governance review for expanded surveillance scope."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "C":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group D: Cross-jurisdiction substitution signal
# ---------------------------------------------------------------------------


class TestCrossJurisdictionSignal:
    def test_multi_jurisdiction_no_local_analysis_medium(self):
        text = (
            "Other cities and municipalities have also made the same substitution from "
            "Flock to Axon ALPR. The national trend reflects widespread migration. "
            "No local governance analysis was conducted."
        )
        results = detect(_doc(text))
        assert _has(results, "multi-jurisdiction-pattern-no-local-analysis")
        f = next(
            f
            for f in results
            if "multi-jurisdiction-pattern-no-local-analysis" in f["id"]
        )
        assert f["severity"] == "medium"

    def test_local_analysis_suppresses_finding(self):
        text = (
            "Similar substitution occurred in other jurisdictions. "
            "Independent local analysis was conducted specific to this jurisdiction's "
            "ALPR deployment and governance requirements."
        )
        results = detect(_doc(text))
        assert not _has(results, "multi-jurisdiction-pattern-no-local-analysis")

    def test_no_alpr_no_cross_jurisdiction_finding(self):
        text = (
            "Other cities have also adopted similar vendor substitutions for office supplies. "
            "No local analysis required for routine procurement."
        )
        results = detect(_doc(text))
        assert not _has(results, "multi-jurisdiction-pattern-no-local-analysis")

    def test_syracuse_denver_reno_fresno_signal(self):
        text = (
            "The Flock to Axon ALPR transition follows the same pattern as in Syracuse "
            "and Denver. License plate reader capability continues. No local governance "
            "analysis was performed."
        )
        results = detect(_doc(text))
        assert _has(results, "multi-jurisdiction-pattern-no-local-analysis")

    def test_finding_contract_group_d(self):
        text = (
            "Similar ALPR vendor substitution occurred across multiple jurisdictions. "
            "No jurisdiction-specific review conducted."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "D":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group E: Capability-based remedy gap
# ---------------------------------------------------------------------------


class TestRemedyGap:
    def test_court_order_vendor_specific_critical(self):
        text = (
            "The consent decree requires that Flock Safety shall not share ALPR data with "
            "out-of-jurisdiction agencies. The City cancelled the Flock Safety ALPR contract "
            "and deployed Axon Enterprise ALPR. License plate reader capability continues."
        )
        results = detect(_doc(text))
        assert _has(results, "court-order-vendor-specific-not-capability-based")
        f = next(
            f
            for f in results
            if "court-order-vendor-specific-not-capability-based" in f["id"]
        )
        assert f["severity"] == "critical"

    def test_policy_obligation_vendor_specific_high(self):
        text = (
            "The Flock Safety contract requires that query logs be audited quarterly. "
            "The City cancelled the Flock Safety ALPR contract. "
            "New license plate reader system deployed."
        )
        results = detect(_doc(text))
        assert _has(results, "policy-obligation-vendor-specific-not-capability-based")
        f = next(
            f
            for f in results
            if "policy-obligation-vendor-specific-not-capability-based" in f["id"]
        )
        assert f["severity"] == "high"

    def test_capability_based_remedy_suppresses_finding(self):
        text = (
            "The consent decree applies to any ALPR vendor regardless of which vendor "
            "the City contracts with; the obligation attaches to the capability. "
            "Flock Safety ALPR contract cancelled. ALPR deployment continues with new vendor."
        )
        results = detect(_doc(text))
        assert not _has(results, "court-order-vendor-specific-not-capability-based")

    def test_no_vendor_obligation_no_remedy_gap(self):
        text = (
            "The City cancelled its ALPR contract and deployed a new license plate reader "
            "system. No court orders or settlement agreements govern the ALPR program."
        )
        results = detect(_doc(text))
        assert not _has(results, "court-order-vendor-specific-not-capability-based")
        assert not _has(
            results, "policy-obligation-vendor-specific-not-capability-based"
        )

    def test_finding_contract_group_e(self):
        text = (
            "Settlement agreement: Flock Safety shall provide audit logs monthly. "
            "ALPR contract terminated. New license plate reader capability deployed."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "E":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Integration / multi-group
# ---------------------------------------------------------------------------


class TestIntegration:
    def test_empty_doc_no_findings(self):
        assert detect({}) == []
        assert detect({"text": ""}) == []
        assert detect({"text": "   "}) == []

    def test_content_key_accepted(self):
        doc = {
            "content": (
                "Flock Safety ALPR contract cancelled. Axon Enterprise ALPR awarded. "
                "License plate reader capability preserved. No usage policy update."
            )
        }
        results = detect(doc)
        assert len(results) > 0

    def test_body_key_accepted(self):
        doc = {
            "body": (
                "ALPR vendor terminated. New license plate reader awarded. "
                "Capability preserved. No governance review."
            )
        }
        results = detect(doc)
        assert len(results) > 0

    def test_full_substitution_scenario_multiple_findings(self):
        text = (
            "The City cancelled its Flock Safety ALPR contract (non-renewal, effective "
            "November 6 2026). The Council awarded a replacement ALPR contract to Axon "
            "Enterprise for an expanded license plate reader network -- significantly larger "
            "coverage, $21,800,000 contract value, greater value than the cancelled contract. "
            "No ALPR usage policy or data retention schedule was updated to name Axon. "
            "Similar substitution has occurred in other cities including Syracuse and Reno. "
            "No local governance analysis was conducted. The existing consent decree requires "
            "that Flock Safety shall not share ALPR data out-of-jurisdiction. No capability-"
            "based governance framework was adopted."
        )
        results = detect(_doc(text))
        assert _has(results, "flock-to-axon-alpr-capability-preserved")
        assert len(results) >= 3
        severities = {f["severity"] for f in results}
        assert "critical" in severities

    def test_all_findings_pass_contract(self):
        text = (
            "Flock Safety ALPR contract cancelled. Axon Enterprise ALPR selected as "
            "replacement. License plate reader capability preserved. No usage policy update. "
            "No governance review for expanded $5,000,000 deployment. Similar substitution "
            "in other municipalities. No local analysis. Settlement: Flock Safety must audit "
            "quarterly. No capability-based remedy. No retention policy updated."
        )
        results = detect(_doc(text))
        for f in results:
            _finding_contract_ok(f)

    def test_fully_governed_substitution_governance_gaps_suppressed(self):
        text = (
            "Flock Safety ALPR contract cancelled. Axon ALPR selected as replacement via "
            "competitive RFP process. The City revised the ALPR usage policy to name Axon "
            "as replacement vendor. Independent local governance analysis conducted. "
            "The consent decree attaches to the ALPR capability regardless of vendor; "
            "vendor-neutral policy adopted."
        )
        results = detect(_doc(text))
        # Governance gap findings should be suppressed when policy is properly updated
        assert not _has(results, "usage-policy-not-updated-at-substitution")
        assert not _has(results, "no-usage-policy-at-substitution")
        # Competitive process suppresses MSA finding
        assert not _has(results, "surveillance-msa-no-competitive-process")
