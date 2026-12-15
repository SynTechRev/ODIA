"""Tests for L-29 through L-32 ALPR governance detectors."""

from __future__ import annotations

from odia_legal.detectors.l29_policy_posting_deficiency import detect as l29_detect
from odia_legal.detectors.l30_retention_overrun import detect as l30_detect
from odia_legal.detectors.l31_hotlist_debt_collection import detect as l31_detect
from odia_legal.detectors.l32_pretrial_ability_to_pay import detect as l32_detect

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _doc(text: str) -> dict:
    return {"text": text}


def _ids(findings: list[dict]) -> set[str]:
    return {f["id"] for f in findings}


# ---------------------------------------------------------------------------
# L-29 Policy Posting Deficiency
# ---------------------------------------------------------------------------


class TestL29PolicyPostingDeficiency:
    def test_empty_doc_returns_no_findings(self):
        assert l29_detect(_doc("")) == []

    def test_no_alpr_text_returns_no_findings(self):
        assert l29_detect(_doc("Annual budget approved by city council.")) == []

    def test_policy_not_publicly_posted(self):
        text = (
            "The ALPR system is deployed at three intersections. "
            "The department has not posted the policy on the public website."
        )
        findings = l29_detect(_doc(text))
        assert any("l29:policy_posting" in f["id"] for f in findings)

    def test_policy_publicly_accessible_no_finding(self):
        text = (
            "The ALPR policy is publicly available on the department website. "
            "The LPR system deployment policy has been posted at the public portal "
            "in compliance with Civil Code 1798.90.52."
        )
        findings = l29_detect(_doc(text))
        assert not any("policy-not-public" in f["id"] for f in findings)

    def test_severity_is_critical_or_high(self):
        text = (
            "The automatic license plate reader system is deployed citywide. "
            "The department has not posted the policy on the public website."
        )
        findings = l29_detect(_doc(text))
        for f in findings:
            assert f["severity"] in {"critical", "high", "medium"}

    def test_finding_has_required_keys(self):
        text = (
            "The ALPR system is deployed at three intersections. "
            "The department has not posted the policy on the public website."
        )
        findings = l29_detect(_doc(text))
        for f in findings:
            assert "id" in f
            assert "issue" in f
            assert "severity" in f
            assert "layer" in f
            assert "details" in f
            assert f["layer"] == "l29_policy_posting_deficiency"

    def test_text_key_fallback(self):
        doc = {"content": "The LPR system policy has not been posted publicly."}
        findings = l29_detect(doc)
        assert isinstance(findings, list)

    def test_no_em_dashes_in_output(self):
        text = (
            "The automatic license plate reader system is deployed citywide. "
            "The ALPR policy has not been posted on the public website."
        )
        findings = l29_detect(_doc(text))
        for f in findings:
            combined = f["issue"] + str(f.get("details", ""))
            assert "—" not in combined
            assert "–" not in combined


# ---------------------------------------------------------------------------
# L-30 Retention Overrun
# ---------------------------------------------------------------------------


class TestL30RetentionOverrun:
    def test_empty_doc_returns_no_findings(self):
        assert l30_detect(_doc("")) == []

    def test_no_alpr_text_returns_no_findings(self):
        assert l30_detect(_doc("The city approved the annual budget today.")) == []

    def test_explicit_retention_exceeds_60_days(self):
        text = (
            "The ALPR system retains all license plate reads for 180 days. "
            "Data is stored on the vendor server."
        )
        findings = l30_detect(_doc(text))
        assert any("l30:retention_overrun" in f["id"] for f in findings)

    def test_60_day_compliant_retention(self):
        text = (
            "The license plate reader data is retained for 60 days. "
            "After 60 days all ALPR reads are automatically purged."
        )
        findings = l30_detect(_doc(text))
        assert not any("explicit-overrun" in f["id"] for f in findings)

    def test_no_retention_schedule_flagged(self):
        text = (
            "ALPR data stored on department servers. "
            "The department has not documented any compliance framework for the ALPR program."
        )
        findings = l30_detect(_doc(text))
        assert any("l30:retention_overrun" in f["id"] for f in findings)

    def test_severity_values_are_valid(self):
        text = (
            "The ALPR system retains data for one year. "
            "No retention schedule has been established."
        )
        findings = l30_detect(_doc(text))
        for f in findings:
            assert f["severity"] in {"critical", "high", "medium"}

    def test_finding_layer_correct(self):
        text = "The LPR system retains data for 365 days."
        findings = l30_detect(_doc(text))
        for f in findings:
            assert f["layer"] == "l30_retention_overrun"

    def test_no_em_dashes_in_output(self):
        text = "The ALPR system retains data for one year."
        findings = l30_detect(_doc(text))
        for f in findings:
            combined = f["issue"] + str(f.get("details", ""))
            assert "—" not in combined
            assert "–" not in combined


# ---------------------------------------------------------------------------
# L-31 Hotlist Debt Collection Pattern
# ---------------------------------------------------------------------------


class TestL31HotlistDebtCollection:
    def test_empty_doc_returns_no_findings(self):
        assert l31_detect(_doc("")) == []

    def test_no_alpr_text_returns_no_findings(self):
        assert (
            l31_detect(_doc("The fire department responded to three incidents.")) == []
        )

    def test_revenue_primary_no_safety_framing(self):
        text = (
            "The ALPR system generated towing revenue of $2.4 million last quarter. "
            "The towing rate increased 34 percent following ALPR deployment."
        )
        findings = l31_detect(_doc(text))
        assert any("revenue-primary" in f["id"] for f in findings)

    def test_revenue_with_safety_framing_medium(self):
        text = (
            "The ALPR system generated towing revenue and also supports stolen vehicle "
            "recovery and public safety objectives. Revenue collected through ALPR "
            "enforcement increased 20 percent."
        )
        findings = l31_detect(_doc(text))
        assert any("medium" == f["severity"] for f in findings)

    def test_auto_tow_no_officer_discretion(self):
        text = (
            "The ALPR hit triggers impound. "
            "The license plate reader system flags the vehicle "
            "and dispatch sends a tow truck automatically."
        )
        findings = l31_detect(_doc(text))
        assert any("auto-tow" in f["id"] for f in findings)
        assert any(f["severity"] == "critical" for f in findings)

    def test_debt_collector_data_sharing(self):
        text = (
            "ALPR data is shared with the collections agency for civil debt collection "
            "purposes. The automatic license plate reader system enables identification "
            "of vehicles belonging to delinquent debt holders."
        )
        findings = l31_detect(_doc(text))
        assert any("debt-collectors" in f["id"] for f in findings)
        assert any(f["severity"] == "critical" for f in findings)

    def test_policy_mismatch(self):
        text = (
            "ALPR shall not be used for revenue generation. ALPR is used only for "
            "public safety. However the department set revenue targets for increasing "
            "towing yield through ALPR enforcement."
        )
        findings = l31_detect(_doc(text))
        assert any("policy" in f["id"] for f in findings)

    def test_finding_has_required_keys(self):
        text = (
            "The ALPR system generated towing revenue. No officer discretion is required "
            "when an ALPR hit triggers an impound order."
        )
        findings = l31_detect(_doc(text))
        for f in findings:
            assert all(k in f for k in ("id", "issue", "severity", "layer", "details"))
            assert f["layer"] == "l31_hotlist_debt_collection"

    def test_no_em_dashes_in_output(self):
        text = (
            "The ALPR system generated towing revenue of $2 million. "
            "No officer discretion is required for impound orders."
        )
        findings = l31_detect(_doc(text))
        for f in findings:
            combined = f["issue"] + str(f.get("details", ""))
            assert "—" not in combined
            assert "–" not in combined


# ---------------------------------------------------------------------------
# L-32 Pretrial Ability-to-Pay Omission
# ---------------------------------------------------------------------------


class TestL32PretrialAbilityToPay:
    def test_empty_doc_returns_no_findings(self):
        assert l32_detect(_doc("")) == []

    def test_no_bail_text_returns_no_findings(self):
        assert (
            l32_detect(_doc("The city approved the annual public works budget.")) == []
        )

    def test_bail_set_no_atp_inquiry(self):
        text = (
            "Bail was set at $50,000. The defendant was held in custody in lieu of bail. "
            "Pretrial detention was ordered."
        )
        findings = l32_detect(_doc(text))
        assert any("bail-set-no-atp" in f["id"] for f in findings)
        assert any(f["severity"] == "critical" for f in findings)

    def test_bail_with_atp_no_critical_finding(self):
        text = (
            "Bail was set at $50,000. An ability-to-pay determination was conducted. "
            "The court found the defendant indigent and reduced bail based on "
            "In re Humphrey financial assessment."
        )
        findings = l32_detect(_doc(text))
        assert not any("bail-set-no-atp" in f["id"] for f in findings)

    def test_boilerplate_atp_flagged(self):
        text = (
            "Bail was set per schedule amount. The standard bail schedule applies. "
            "No individualized financial inquiry was conducted."
        )
        findings = l32_detect(_doc(text))
        assert any("boilerplate" in f["id"] for f in findings)

    def test_monitoring_fee_no_atp(self):
        text = (
            "Electronic monitoring fee of $15 per day required as pretrial condition. "
            "GPS monitoring fee is charged to the defendant."
        )
        findings = l32_detect(_doc(text))
        assert any("monitoring-fee" in f["id"] for f in findings)
        assert any(f["severity"] == "critical" for f in findings)

    def test_monitoring_fee_with_atp_no_critical(self):
        text = (
            "Electronic monitoring fee of $15 per day required as pretrial condition. "
            "Fee waived based on financial hardship. Ability-to-pay determination "
            "conducted prior to imposing monitoring fee."
        )
        findings = l32_detect(_doc(text))
        assert not any("monitoring-fee-no-atp" in f["id"] for f in findings)

    def test_alpr_pipeline_no_atp(self):
        text = (
            "The defendant was arrested following an ALPR hit on the hotlist. "
            "The license plate reader detection resulted in arrest and booking. "
            "No Humphrey compliance protocol is documented for ALPR arrests."
        )
        findings = l32_detect(_doc(text))
        assert any("alpr-arrest-pipeline" in f["id"] for f in findings)

    def test_policy_humphrey_silence(self):
        text = (
            "The department arrest policy governs all booking procedures. "
            "The pretrial release policy sets standard procedures for all arrests. "
            "The detention policy establishes protocols for bail hearings."
        )
        findings = l32_detect(_doc(text))
        assert any("policy-silent-on-humphrey" in f["id"] for f in findings)

    def test_finding_has_required_keys(self):
        text = (
            "Bail was set at $25,000. Pretrial detention ordered. "
            "No ability-to-pay inquiry was conducted."
        )
        findings = l32_detect(_doc(text))
        for f in findings:
            assert all(k in f for k in ("id", "issue", "severity", "layer", "details"))
            assert f["layer"] == "l32_pretrial_ability_to_pay"

    def test_no_em_dashes_in_output(self):
        text = (
            "Bail was set at $50,000. No ability-to-pay inquiry was conducted. "
            "The pretrial detention policy does not reference Humphrey."
        )
        findings = l32_detect(_doc(text))
        for f in findings:
            combined = f["issue"] + str(f.get("details", ""))
            assert "—" not in combined
            assert "–" not in combined


# ---------------------------------------------------------------------------
# detector_tools wiring smoke tests
# ---------------------------------------------------------------------------


class TestDetectorToolsWiring:
    """Smoke tests verifying L-29 through L-32 appear in DETECTOR_TOOLS and
    SchwartzDetectorRegistry."""

    def test_detector_tools_has_19_entries(self):
        from oraculus_di_auditor.tools.detector_tools import DETECTOR_TOOLS

        assert len(DETECTOR_TOOLS) == 19

    def test_l29_through_l32_in_detector_tools(self):
        from oraculus_di_auditor.tools.detector_tools import DETECTOR_TOOLS

        names = {t.name for t in DETECTOR_TOOLS}
        assert "run_l29_policy_posting_deficiency" in names
        assert "run_l30_retention_overrun" in names
        assert "run_l31_hotlist_debt_collection" in names
        assert "run_l32_pretrial_ability_to_pay" in names

    def test_schwartz_registry_has_9_detectors(self):
        from oraculus_di_auditor.tools.detector_tools import SchwartzDetectorRegistry

        assert len(SchwartzDetectorRegistry._detect_fns) == 9
        assert len(SchwartzDetectorRegistry._names) == 9

    def test_l29_tool_returns_valid_json(self):
        import json

        from oraculus_di_auditor.tools.detector_tools import (
            run_l29_policy_posting_deficiency,
        )

        result = run_l29_policy_posting_deficiency.invoke(
            {
                "doc_context_json": '{"document_id": "test-1", "text": '
                '"The ALPR system is deployed. The policy has not been posted publicly."}'
            }
        )
        findings = json.loads(result)
        assert isinstance(findings, list)

    def test_l32_tool_returns_valid_json(self):
        import json

        from oraculus_di_auditor.tools.detector_tools import (
            run_l32_pretrial_ability_to_pay,
        )

        result = run_l32_pretrial_ability_to_pay.invoke(
            {
                "doc_context_json": '{"document_id": "test-2", "text": '
                '"Bail was set at $50000. No ability-to-pay inquiry conducted."}'
            }
        )
        findings = json.loads(result)
        assert isinstance(findings, list)
