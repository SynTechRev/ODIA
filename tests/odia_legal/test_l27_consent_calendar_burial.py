"""Tests for L-27 Consent Calendar Burial detector."""

from odia_legal.detectors.l27_consent_calendar_burial import detect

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
    assert f["id"].startswith("legal:l27:")
    assert f["severity"] in {"low", "medium", "high", "critical"}
    assert f["layer"] == "l27_consent_calendar_burial"
    assert "governance_layer" in f["details"]
    assert "pattern_group" in f["details"]
    assert "detail" in f["details"]


# ---------------------------------------------------------------------------
# Group A: Calendar placement anomaly
# ---------------------------------------------------------------------------


class TestCalendarPlacement:
    def test_surveillance_on_consent_no_deliberation_high(self):
        text = (
            "Item 7 on the consent calendar: approval of Flock Safety ALPR contract. "
            "No staff report was included in the agenda packet."
        )
        results = detect(_doc(text))
        assert _has(results, "surveillance-item-on-consent-no-deliberation")
        f = next(
            f
            for f in results
            if "surveillance-item-on-consent-no-deliberation" in f["id"]
        )
        assert f["severity"] == "high"

    def test_consent_item_no_staff_report_medium(self):
        text = (
            "Consent agenda item 3: license plate reader system purchase. "
            "Attached hereto as Exhibit A."
        )
        results = detect(_doc(text))
        assert _has(results, "consent-item-no-staff-report")
        f = next(f for f in results if "consent-item-no-staff-report" in f["id"])
        assert f["severity"] == "medium"

    def test_pulled_from_consent_suppresses_no_deliberation(self):
        text = (
            "ALPR contract was placed on the consent calendar but was pulled for discussion "
            "by Council Member Smith. Individual vote was taken. Staff report provided."
        )
        results = detect(_doc(text))
        assert not _has(results, "surveillance-item-on-consent-no-deliberation")

    def test_no_consent_calendar_no_findings(self):
        text = (
            "The council voted individually on the Flock Safety ALPR contract. "
            "Public hearing was held. Staff report included with fiscal impact analysis."
        )
        results = detect(_doc(text))
        assert results == []

    def test_non_surveillance_consent_no_findings(self):
        text = (
            "Consent calendar item: approval of park maintenance contract. "
            "No staff report included."
        )
        results = detect(_doc(text))
        assert results == []

    def test_staff_report_suppresses_no_staff_report_finding(self):
        text = (
            "Consent calendar item: Flock Safety ALPR system. "
            "Staff report and fiscal impact analysis included in agenda packet."
        )
        results = detect(_doc(text))
        assert not _has(results, "consent-item-no-staff-report")

    def test_finding_contract_group_a(self):
        text = (
            "Block vote item: surveillance camera network installation. "
            "No separate deliberation on record."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "A":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group B: Attachment obfuscation
# ---------------------------------------------------------------------------


class TestAttachmentObfuscation:
    def test_hex_attachment_surveillance_consent_high(self):
        text = (
            "Consent calendar: ALPR contract. See attachment "
            "a3f9b2c1-4e7d-4a8f-9012-b5c3d6e7f890 for contract terms."
        )
        results = detect(_doc(text))
        assert _has(results, "hex-named-attachment-surveillance-consent")
        f = next(
            f for f in results if "hex-named-attachment-surveillance-consent" in f["id"]
        )
        assert f["severity"] == "high"

    def test_uuid_attachment_body_camera_consent_high(self):
        text = (
            "Consent agenda item 4: body-worn camera program expansion. "
            "Contract document: 1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d."
        )
        results = detect(_doc(text))
        assert _has(results, "hex-named-attachment-surveillance-consent")

    def test_non_descriptive_no_title_surveillance_medium(self):
        text = (
            "Omnibus motion includes item for Flock Safety. See attached. "
            "Available upon request."
        )
        results = detect(_doc(text))
        assert _has(results, "non-descriptive-attachment-no-contract-title")
        f = next(
            f
            for f in results
            if "non-descriptive-attachment-no-contract-title" in f["id"]
        )
        assert f["severity"] == "medium"

    def test_descriptive_title_suppresses_non_descriptive(self):
        text = (
            "Consent calendar: See attached Master Service Agreement for ALPR deployment "
            "with Flock Safety. Attachment on file with clerk."
        )
        results = detect(_doc(text))
        assert not _has(results, "non-descriptive-attachment-no-contract-title")

    def test_no_consent_no_obfuscation_findings(self):
        text = (
            "Individual agenda item: surveillance camera contract. "
            "Attachment a3f9b2c1-4e7d-4a8f-9012-b5c3d6e7f890."
        )
        results = detect(_doc(text))
        assert not _has(results, "hex-named-attachment-surveillance-consent")

    def test_finding_contract_group_b(self):
        text = (
            "Consent calendar: license plate reader contract. "
            "File 0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d attached."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "B":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group C: Dollar threshold burial
# ---------------------------------------------------------------------------


class TestDollarThresholdBurial:
    def test_surveillance_high_value_no_review_critical(self):
        text = (
            "Consent calendar: approval of $1,500,000 Flock Safety ALPR contract. "
            "No fiscal committee review on record."
        )
        results = detect(_doc(text))
        assert _has(results, "high-value-surveillance-contract-no-review")
        f = next(
            f
            for f in results
            if "high-value-surveillance-contract-no-review" in f["id"]
        )
        assert f["severity"] == "critical"

    def test_sole_source_consent_no_fiscal_review_high(self):
        text = (
            "Consent agenda: sole source waiver for $425,000 body camera system. "
            "Waiving competitive bid requirement."
        )
        results = detect(_doc(text))
        assert _has(results, "sole-source-consent-no-fiscal-review")
        f = next(
            f for f in results if "sole-source-consent-no-fiscal-review" in f["id"]
        )
        assert f["severity"] == "high"

    def test_fiscal_review_suppresses_surveillance_no_review(self):
        text = (
            "Consent calendar: $2,000,000 surveillance camera network. "
            "Finance committee reviewed and approved. City council deliberation on record."
        )
        results = detect(_doc(text))
        assert not _has(results, "high-value-surveillance-contract-no-review")

    def test_no_consent_no_threshold_findings(self):
        text = (
            "Individual agenda item: $1,200,000 ALPR contract. "
            "City council reviewed and approved by separate vote."
        )
        results = detect(_doc(text))
        assert not _has(results, "high-value-surveillance-contract-no-review")
        assert not _has(results, "sole-source-consent-no-fiscal-review")

    def test_low_value_consent_no_findings(self):
        text = (
            "Consent calendar: $5,000 office supplies purchase. "
            "No competitive bid required."
        )
        results = detect(_doc(text))
        assert not _has(results, "sole-source-consent-no-fiscal-review")
        assert not _has(results, "high-value-surveillance-contract-no-review")

    def test_finding_contract_group_c(self):
        text = (
            "Consent agenda: sole source award $850,000 drone surveillance system. "
            "Exempt from competitive bidding."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "C":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group D: Surveillance policy adoption by consent
# ---------------------------------------------------------------------------


class TestSurveillancePolicyByConsent:
    def test_ab481_consent_no_engagement_critical(self):
        text = (
            "Consent calendar: adopting the AB 481 surveillance technology use policy "
            "for ALPR deployment. The city manager certified administrative compliance."
        )
        results = detect(_doc(text))
        assert _has(results, "ab481-policy-adopted-consent-no-engagement")
        f = next(
            f
            for f in results
            if "ab481-policy-adopted-consent-no-engagement" in f["id"]
        )
        assert f["severity"] == "critical"
        assert "Gov. Code" in f["details"].get("statute", "")

    def test_surveillance_policy_consent_no_ab481_high(self):
        text = (
            "Consent calendar: approving the ALPR use policy. "
            "The agenda contains no statutory governance framework."
        )
        results = detect(_doc(text))
        assert _has(results, "surveillance-policy-consent-no-ab481-citation")
        f = next(
            f
            for f in results
            if "surveillance-policy-consent-no-ab481-citation" in f["id"]
        )
        assert f["severity"] == "high"

    def test_public_engagement_suppresses_ab481_finding(self):
        text = (
            "Consent calendar: adopting AB 481 surveillance technology use policy. "
            "Sixty-day comment period was held. Community input received at public workshop."
        )
        results = detect(_doc(text))
        assert not _has(results, "ab481-policy-adopted-consent-no-engagement")

    def test_no_consent_no_policy_findings(self):
        text = (
            "Individual vote: adopting AB 481 surveillance technology use policy "
            "after sixty-day notice period and public workshop."
        )
        results = detect(_doc(text))
        assert not _has(results, "ab481-policy-adopted-consent-no-engagement")
        assert not _has(results, "surveillance-policy-consent-no-ab481-citation")

    def test_finding_contract_group_d(self):
        text = (
            "Omnibus motion: establishing the surveillance technology use policy. "
            "No AB 481 reference. No public engagement period on record."
        )
        results = detect(_doc(text))
        for f in results:
            if f["details"].get("pattern_group") == "D":
                _finding_contract_ok(f)


# ---------------------------------------------------------------------------
# Group E: Vendor MSA burial
# ---------------------------------------------------------------------------


class TestVendorMsaBurial:
    def test_surveillance_msa_auto_renewal_consent_critical(self):
        text = (
            "Consent calendar: five-year Master Service Agreement with Axon Enterprise "
            "for body-worn camera program. Contract renews automatically unless cancelled "
            "60 days prior to renewal date."
        )
        results = detect(_doc(text))
        assert _has(results, "surveillance-msa-auto-renewal-consent-burial")
        f = next(
            f
            for f in results
            if "surveillance-msa-auto-renewal-consent-burial" in f["id"]
        )
        assert f["severity"] == "critical"

    def test_surveillance_msa_no_competitive_process_high(self):
        text = (
            "Consent agenda: 3-year MSA with Flock Safety for ALPR deployment. "
            "No formal solicitation process documented in the procurement record."
        )
        results = detect(_doc(text))
        assert _has(results, "surveillance-msa-no-competitive-process")
        f = next(
            f for f in results if "surveillance-msa-no-competitive-process" in f["id"]
        )
        assert f["severity"] == "high"

    def test_competitive_process_suppresses_no_process_finding(self):
        text = (
            "Consent calendar: 5-year MSA with Axon for body camera program. "
            "Competitive RFP process conducted. Proposal evaluation completed."
        )
        results = detect(_doc(text))
        assert not _has(results, "surveillance-msa-no-competitive-process")

    def test_non_surveillance_msa_no_findings(self):
        text = (
            "Consent calendar: 3-year Master Service Agreement with office cleaning vendor. "
            "Auto-renewing contract. No RFP conducted."
        )
        results = detect(_doc(text))
        assert not _has(results, "surveillance-msa-auto-renewal-consent-burial")
        assert not _has(results, "surveillance-msa-no-competitive-process")

    def test_no_msa_no_findings(self):
        text = (
            "Consent calendar: annual drone maintenance contract with Axon. "
            "One-year term only."
        )
        results = detect(_doc(text))
        assert not _has(results, "surveillance-msa-auto-renewal-consent-burial")

    def test_finding_contract_group_e(self):
        text = (
            "Block vote: multi-year license agreement with Flock Group for license plate "
            "reader network. Evergreen clause. No competitive bid."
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
                "Consent calendar: adopting AB 481 surveillance technology policy. "
                "No public engagement period. No staff report."
            )
        }
        results = detect(doc)
        assert len(results) > 0

    def test_body_key_accepted(self):
        doc = {
            "body": (
                "Omnibus motion: Flock Safety ALPR Master Service Agreement, 5 years. "
                "Auto-renewing. No RFP."
            )
        }
        results = detect(doc)
        assert len(results) > 0

    def test_max_severity_scenario(self):
        text = (
            "Consent calendar item 12: (a) adoption of AB 481 surveillance technology "
            "use policy for ALPR deployment -- no sixty-day comment period; "
            "(b) five-year auto-renewing Master Service Agreement with Flock Safety, "
            "$1,800,000 total; (c) attachment 3f8a7b2c-1d9e-4f5a-8b6c-2d3e4f5a6b7c; "
            "sole source waiver. No fiscal committee review. No staff report."
        )
        results = detect(_doc(text))
        severities = {f["severity"] for f in results}
        assert "critical" in severities
        assert len(results) >= 3

    def test_all_findings_pass_contract(self):
        text = (
            "Consent calendar: five-year Master Service Agreement for ALPR and "
            "body-worn camera program with Axon Enterprise. AB 481 use policy adoption. "
            "Sole source, $2,100,000. No RFP. No public engagement. "
            "Attachment 0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d. Auto-renewing contract."
        )
        results = detect(_doc(text))
        for f in results:
            _finding_contract_ok(f)
