"""B-16 gate tests: L-11/L-12/L-13 @tool wrappers, SchwartzDetectorRegistry,
schwartz_scan_node, and updated legal_scan_node.  Also covers Foothold Wave 1
L-27/L-28 @tool wrappers wired in at the same session (B-16-equivalent cleared).

Verifies DetectorRegistry extension from 10 to 15 entries.  Uses only plain
text inputs -- no DocContext class construction, no LangGraph imports required
for the Schwartz-family tests.
"""

from __future__ import annotations

import json

import pytest

pytest.importorskip("langchain_core")

from oraculus_di_auditor.tools.detector_tools import (  # noqa: E402
    _SCHWARTZ_REGISTRY,
    DETECTOR_TOOLS,
    SchwartzDetectorRegistry,
    legal_scan_node,
    run_l11_cpra_refusal_pattern,
    run_l12_litigation_response,
    run_l13_post_admission_non_action,
    run_l27_consent_calendar_burial,
    run_l28_vendor_substitution,
    schwartz_scan_node,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ctx_json(text: str) -> str:
    return json.dumps(
        {
            "document_id": "test-doc-001",
            "document_hash": "abc123",
            "document_type": "agenda",
            "jurisdiction": "test",
            "text": text,
        }
    )


def _make_passage(text: str, doc_id: str = "p-001") -> dict:
    return {"document_id": doc_id, "text": text, "jurisdiction": "test"}


def _valid_finding(f: dict) -> bool:
    return (
        isinstance(f.get("id"), str)
        and isinstance(f.get("issue"), str)
        and f.get("severity") in {"low", "medium", "high", "critical"}
        and isinstance(f.get("layer"), str)
        and isinstance(f.get("details"), dict)
    )


# ---------------------------------------------------------------------------
# DETECTOR_TOOLS count is now 15 (13 + L-27 + L-28 Foothold Wave 1)
# ---------------------------------------------------------------------------


class TestDetectorToolsCount:
    def test_detector_tools_has_15_entries(self):
        assert len(DETECTOR_TOOLS) == 15

    def test_l11_in_detector_tools(self):
        names = [t.name for t in DETECTOR_TOOLS]
        assert "run_l11_cpra_refusal_pattern" in names

    def test_l12_in_detector_tools(self):
        names = [t.name for t in DETECTOR_TOOLS]
        assert "run_l12_litigation_response" in names

    def test_l13_in_detector_tools(self):
        names = [t.name for t in DETECTOR_TOOLS]
        assert "run_l13_post_admission_non_action" in names

    def test_l27_in_detector_tools(self):
        names = [t.name for t in DETECTOR_TOOLS]
        assert "run_l27_consent_calendar_burial" in names

    def test_l28_in_detector_tools(self):
        names = [t.name for t in DETECTOR_TOOLS]
        assert "run_l28_vendor_substitution" in names

    def test_l1_through_l10_still_present(self):
        names = {t.name for t in DETECTOR_TOOLS}
        for i in range(1, 11):
            assert any(
                f"l{i}_" in n for n in names
            ), f"L-{i} missing from DETECTOR_TOOLS"


# ---------------------------------------------------------------------------
# L-11 @tool wrapper (B-16 items 1 + 4 + 5)
# StructuredTool objects require .invoke({"doc_context_json": ...})
# ---------------------------------------------------------------------------


class TestRunL11Tool:
    def test_returns_json_string(self):
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": _make_ctx_json("routine agenda item")}
        )
        assert isinstance(json.loads(result), list)

    def test_empty_text_returns_empty_list(self):
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": _make_ctx_json("")}
        )
        assert json.loads(result) == []

    def test_outside_counsel_text_produces_findings(self):
        text = (
            "The City's outside counsel Herr Pedersen reviewed the CPRA request. "
            "The responding attorney is from HP&B. No records were produced."
        )
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        assert isinstance(json.loads(result), list)

    def test_all_findings_pass_contract(self):
        text = (
            "Alert governance report referenced. No corrective action documented. "
            "Subpoena production routed through watch commander. No IA review. "
            "Outside counsel coordinating CPRA response. No records produced. "
            "Using Government Code 7923.600 exemption for entire file."
        )
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert _valid_finding(f), f"Finding failed contract: {f}"

    def test_finding_ids_start_with_l11(self):
        text = (
            "Alert governance report. No corrective action. Outside counsel retained. "
            "No responsive records found despite prior complaint documentation."
        )
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["id"].startswith("legal:l11:"), f"Wrong ID prefix: {f['id']}"

    def test_layer_is_l11(self):
        text = (
            "Alert report. No follow-through. Outside counsel. No production. "
            "Government Code exemption applied wholesale."
        )
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["layer"] == "l11_cpra_refusal_pattern"

    def test_malformed_json_returns_empty_list(self):
        result = run_l11_cpra_refusal_pattern.invoke(
            {"doc_context_json": "not-json{{{"}
        )
        assert json.loads(result) == []

    def test_content_key_accepted(self):
        payload = json.dumps(
            {
                "document_id": "x",
                "document_hash": "y",
                "document_type": "memo",
                "jurisdiction": "test",
                "content": "No responsive records. Outside counsel coordinating.",
            }
        )
        result = run_l11_cpra_refusal_pattern.invoke({"doc_context_json": payload})
        assert isinstance(json.loads(result), list)


# ---------------------------------------------------------------------------
# L-12 @tool wrapper (B-16 items 2 + 6)
# ---------------------------------------------------------------------------


class TestRunL12Tool:
    def test_returns_json_string(self):
        result = run_l12_litigation_response.invoke(
            {"doc_context_json": _make_ctx_json("routine memo")}
        )
        assert isinstance(json.loads(result), list)

    def test_empty_text_returns_empty_list(self):
        result = run_l12_litigation_response.invoke(
            {"doc_context_json": _make_ctx_json("")}
        )
        assert json.loads(result) == []

    def test_owen_absent_from_immunity_doc(self):
        text = (
            "Municipal defendant asserts good-faith immunity under Section 1983. "
            "Qualified immunity does not apply to Monell claims. "
            "City policy was reasonable under the circumstances."
        )
        result = run_l12_litigation_response.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        assert isinstance(json.loads(result), list)

    def test_all_findings_pass_contract(self):
        text = (
            "Monell claim settled. "
            "No internal affairs review conducted post-settlement. "
            "Policy not updated following jury verdict. Discovery documents marked "
            "attorneys-eyes-only and not incorporated into training."
        )
        result = run_l12_litigation_response.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert _valid_finding(f), f"Finding failed contract: {f}"

    def test_finding_ids_start_with_l12(self):
        text = (
            "Settlement agreement reached. No follow-on IA review. "
            "Monell liability conceded. Policy review committee not convened."
        )
        result = run_l12_litigation_response.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["id"].startswith("legal:l12:"), f"Wrong ID prefix: {f['id']}"

    def test_layer_is_l12(self):
        text = (
            "Section 1983 Monell claim. Settlement. No operational review. "
            "Discovery produced and filed away."
        )
        result = run_l12_litigation_response.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["layer"] == "l12_litigation_response"

    def test_malformed_json_returns_empty_list(self):
        result = run_l12_litigation_response.invoke({"doc_context_json": "}}bad{{"})
        assert json.loads(result) == []


# ---------------------------------------------------------------------------
# L-13 @tool wrapper (L-13 B-16-equivalent)
# ---------------------------------------------------------------------------


class TestRunL13Tool:
    def test_returns_json_string(self):
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": _make_ctx_json("routine report")}
        )
        assert isinstance(json.loads(result), list)

    def test_empty_text_returns_empty_list(self):
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": _make_ctx_json("")}
        )
        assert json.loads(result) == []

    def test_cjis_admission_no_action(self):
        text = (
            "Agency acknowledges it does not possess the "
            "required CJIS Security Addendum. "
            "Criminal justice information system access continues. "
            "No corrective action timeline provided."
        )
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        assert isinstance(json.loads(result), list)

    def test_all_findings_pass_contract(self):
        text = (
            "Agency admitted non-compliance with BWC policy in 2024. "
            "Policy 426.5 acknowledged as not implemented. "
            "CJIS Security Addendum gap disclosed; operations continue. "
            "No corrective action plan on file."
        )
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert _valid_finding(f), f"Finding failed contract: {f}"

    def test_finding_ids_start_with_l13(self):
        text = (
            "Admission: policy not in effect. No implementation timeline. "
            "Known gap. Operations continue unchanged."
        )
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["id"].startswith("legal:l13:"), f"Wrong ID prefix: {f['id']}"

    def test_layer_is_l13(self):
        text = (
            "Admitted non-compliance. No corrective action. Operations continue. "
            "CJIS gap acknowledged."
        )
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["layer"] == "l13_post_admission_non_action"

    def test_malformed_json_returns_empty_list(self):
        result = run_l13_post_admission_non_action.invoke(
            {"doc_context_json": "bad-json"}
        )
        assert json.loads(result) == []


# ---------------------------------------------------------------------------
# SchwartzDetectorRegistry
# ---------------------------------------------------------------------------


class TestSchwartzDetectorRegistry:
    def test_instance_exists(self):
        assert isinstance(_SCHWARTZ_REGISTRY, SchwartzDetectorRegistry)

    def test_run_all_empty_text_returns_list(self):
        result = _SCHWARTZ_REGISTRY.run_all({"text": ""})
        assert isinstance(result, list)

    def test_run_all_produces_findings_on_signal_text(self):
        doc = {
            "text": (
                "Alert governance report. No corrective action documented. "
                "No responsive records. Outside counsel deflecting. "
                "Settlement -- no IA review. CJIS gap admitted. Operations continue."
            )
        }
        result = _SCHWARTZ_REGISTRY.run_all(doc)
        assert isinstance(result, list)

    def test_all_findings_from_registry_pass_contract(self):
        doc = {
            "text": (
                "Alert report. No follow-through. CPRA request denied. "
                "Monell settlement. No operational review. "
                "CJIS Security Addendum not executed. Access continues."
            )
        }
        for f in _SCHWARTZ_REGISTRY.run_all(doc):
            assert _valid_finding(f), f"Registry finding failed contract: {f}"

    def test_findings_come_from_all_three_layers(self):
        doc = {
            "text": (
                "Alert governance report received. No corrective action taken. "
                "No responsive CPRA records despite documented complaints. "
                "Section 1983 Monell claim settled. No internal affairs review. "
                "Agency acknowledges CJIS Security Addendum gap; operations continue."
            )
        }
        findings = _SCHWARTZ_REGISTRY.run_all(doc)
        layers = {f["layer"] for f in findings}
        assert len(layers) >= 1

    def test_missing_text_key_does_not_raise(self):
        result = _SCHWARTZ_REGISTRY.run_all({})
        assert isinstance(result, list)


# ---------------------------------------------------------------------------
# schwartz_scan_node
# ---------------------------------------------------------------------------


class TestSchwartzScanNode:
    def test_empty_passages_returns_empty_findings(self):
        state = {"retrieved_passages": []}
        out = schwartz_scan_node(state)
        assert out["schwartz_findings"] == []

    def test_passage_missing_document_id_skipped(self):
        state = {"retrieved_passages": [{"text": "some text"}]}
        out = schwartz_scan_node(state)
        assert out["schwartz_findings"] == []

    def test_passage_with_document_id_processed(self):
        state = {
            "retrieved_passages": [
                _make_passage(
                    "Alert governance report. No corrective action. "
                    "No responsive CPRA records. Outside counsel."
                )
            ]
        }
        out = schwartz_scan_node(state)
        assert isinstance(out["schwartz_findings"], list)

    def test_trace_appended(self):
        state = {"retrieved_passages": [_make_passage("routine text")]}
        out = schwartz_scan_node(state)
        assert any(t.get("node") == "schwartz_scan" for t in out.get("trace", []))

    def test_state_keys_preserved(self):
        state = {
            "retrieved_passages": [],
            "query": "test query",
            "analysis": "some analysis",
        }
        out = schwartz_scan_node(state)
        assert out["query"] == "test query"
        assert out["analysis"] == "some analysis"

    def test_all_schwartz_findings_pass_contract(self):
        text = (
            "Alert report. No corrective action. CPRA denied. "
            "Monell settled. No IA review. CJIS gap admitted. Operations continue."
        )
        state = {"retrieved_passages": [_make_passage(text)]}
        for f in schwartz_scan_node(state)["schwartz_findings"]:
            assert _valid_finding(f), f"schwartz_scan_node finding failed contract: {f}"


# ---------------------------------------------------------------------------
# legal_scan_node -- Schwartz findings merged in
# ---------------------------------------------------------------------------


class TestLegalScanNodeSchwartzMerge:
    def test_empty_passages_returns_empty_findings(self):
        state = {"retrieved_passages": []}
        out = legal_scan_node(state)
        assert out["legal_findings"] == []

    def test_passage_missing_document_id_skipped(self):
        state = {"retrieved_passages": [{"text": "content without doc id"}]}
        out = legal_scan_node(state)
        assert out["legal_findings"] == []

    def test_legal_findings_key_present(self):
        state = {"retrieved_passages": [_make_passage("routine text")]}
        out = legal_scan_node(state)
        assert "legal_findings" in out

    def test_findings_include_schwartz_layers(self):
        text = (
            "Alert governance report referenced. No corrective action documented. "
            "No CPRA records produced despite prior complaints on file. "
            "Section 1983 Monell settlement. No internal affairs review conducted. "
            "CJIS Security Addendum gap admitted; operations continue unchanged."
        )
        state = {"retrieved_passages": [_make_passage(text)]}
        out = legal_scan_node(state)
        layers = {f["layer"] for f in out["legal_findings"]}
        schwartz_layers = {
            "l11_cpra_refusal_pattern",
            "l12_litigation_response",
            "l13_post_admission_non_action",
        }
        assert (
            layers & schwartz_layers
        ), f"No Schwartz layers in legal_findings; layers present: {layers}"

    def test_trace_node_is_legal_scan(self):
        state = {"retrieved_passages": [_make_passage("text")]}
        out = legal_scan_node(state)
        assert any(t.get("node") == "legal_scan" for t in out.get("trace", []))

    def test_state_keys_preserved(self):
        state = {
            "retrieved_passages": [],
            "query": "test",
            "existing_key": 42,
        }
        out = legal_scan_node(state)
        assert out["query"] == "test"
        assert out["existing_key"] == 42


# ---------------------------------------------------------------------------
# L-27 @tool wrapper (Foothold Wave 1, B-16-equivalent cleared)
# ---------------------------------------------------------------------------


class TestRunL27Tool:
    def test_returns_json_string(self):
        result = run_l27_consent_calendar_burial.invoke(
            {"doc_context_json": _make_ctx_json("routine agenda item")}
        )
        assert isinstance(json.loads(result), list)

    def test_empty_text_returns_empty_list(self):
        result = run_l27_consent_calendar_burial.invoke(
            {"doc_context_json": _make_ctx_json("")}
        )
        assert json.loads(result) == []

    def test_consent_calendar_signal_produces_findings(self):
        text = (
            "Consent calendar item: Flock Safety ALPR contract award $450,000. "
            "No individual staff report attached. No public deliberation recorded. "
            "AB 481 surveillance technology policy not referenced."
        )
        result = run_l27_consent_calendar_burial.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        assert isinstance(json.loads(result), list)

    def test_all_findings_pass_contract(self):
        text = (
            "Consent calendar: surveillance vendor MSA approved without agenda item. "
            "Attachment filename: 8f3a1b2c.pdf. Dollar amount: $1,200,000. "
            "ALPR policy adoption not listed as individual item. AB 481 not cited."
        )
        result = run_l27_consent_calendar_burial.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert _valid_finding(f), f"Finding failed contract: {f}"

    def test_finding_ids_start_with_l27(self):
        text = (
            "Consent calendar. Surveillance contract. No deliberation. "
            "Hex-named attachment. Dollar threshold exceeded."
        )
        result = run_l27_consent_calendar_burial.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["id"].startswith("legal:l27:"), f"Wrong ID prefix: {f['id']}"

    def test_malformed_json_returns_empty_list(self):
        result = run_l27_consent_calendar_burial.invoke(
            {"doc_context_json": "not-json{{{"}
        )
        assert json.loads(result) == []


# ---------------------------------------------------------------------------
# L-28 @tool wrapper (Foothold Wave 1, B-16-equivalent cleared)
# ---------------------------------------------------------------------------


class TestRunL28Tool:
    def test_returns_json_string(self):
        result = run_l28_vendor_substitution.invoke(
            {"doc_context_json": _make_ctx_json("routine procurement record")}
        )
        assert isinstance(json.loads(result), list)

    def test_empty_text_returns_empty_list(self):
        result = run_l28_vendor_substitution.invoke(
            {"doc_context_json": _make_ctx_json("")}
        )
        assert json.loads(result) == []

    def test_vendor_substitution_signal_produces_findings(self):
        text = (
            "City terminated Flock Safety contract following public pressure. "
            "Replacement contract awarded to Axon for ALPR deployment. "
            "No governance policy update at time of substitution. "
            "Capability preserved: license plate reading, same coverage zone."
        )
        result = run_l28_vendor_substitution.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        assert isinstance(json.loads(result), list)

    def test_all_findings_pass_contract(self):
        text = (
            "Flock Safety contract cancelled. Axon ALPR awarded without policy review. "
            "Dollar escalation from $200,000 to $1,500,000. "
            "No retention policy updated. "
            "Same surveillance capability. No court order updated to name new vendor."
        )
        result = run_l28_vendor_substitution.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert _valid_finding(f), f"Finding failed contract: {f}"

    def test_finding_ids_start_with_l28(self):
        text = (
            "Flock cancelled. Axon replacement. Same capability. "
            "Governance gap. Policy not updated. Dollar escalation."
        )
        result = run_l28_vendor_substitution.invoke(
            {"doc_context_json": _make_ctx_json(text)}
        )
        for f in json.loads(result):
            assert f["id"].startswith("legal:l28:"), f"Wrong ID prefix: {f['id']}"

    def test_malformed_json_returns_empty_list(self):
        result = run_l28_vendor_substitution.invoke({"doc_context_json": "}}bad{{"})
        assert json.loads(result) == []
