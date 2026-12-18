# Connection 14: Audit Methodology Memorandum

**Classification**: Internal Technical Reference
**Series**: ODIA Methodology Documentation
**Status**: Operative (Dec 18, 2026)
**Supersedes**: None (inaugural edition)

---

## 1. Purpose and Scope

This memorandum establishes the operative audit methodology for Oraculus DI Auditor (ODIA)
across the following four domains:

1. ODIA Compute Dependencies and Pipeline Integrity
2. S.A.B.E.R. Merkle Architecture and Cryptographic Chain
3. Guardian Group Threshold-Crypto State and Key Custodianship
4. Chain-of-Custody Protocols for Anomaly Findings

It serves as the foundational reference for expert witness testimony, scholarly publication
(D8), and downstream legal proceedings under S.1983. All audit conclusions produced by
the ODIA platform must be traceable to the methodology defined here.

---

## 2. ODIA Compute Dependencies

### 2.1 Detector Pipeline

ODIA runs a 15-layer detector corpus in production:

| Layer | Identifier | Family | Status |
|---|---|---|---|
| L-1 | l1_statutory_applicability | odia_legal | Active |
| L-2 | l2_procedural_compliance | odia_legal | Active |
| L-3 | l3_exemption_misapplication | odia_legal | Active |
| L-4 | l4_ministerial_duty | odia_legal | Active |
| L-5 | l5_federal_grant_compliance | odia_legal | Active |
| L-6 | l6_constitutional_implication | odia_legal | Active |
| L-7 | l7_regulatory_authority | odia_legal | Active |
| L-8 | l8_case_law_currency | odia_legal | Active |
| L-9 | l9_statute_citation_auditor | odia_legal | Active |
| L-10 | l10_balancing_test | odia_legal | Active |
| L-11 | l11_cpra_refusal_pattern | Schwartz three-element | Active |
| L-12 | l12_litigation_response | Schwartz three-element | Active |
| L-13 | l13_post_admission_non_action | Schwartz three-element | Active |
| L-27 | l27_consent_calendar_burial | SB 1421 Disclosure Pattern | Active |
| L-28 | l28_vendor_substitution | Vendor Substitution Anomaly | Active |

All detectors are pure functions: `(doc_or_docs) -> list[dict]`. The anomaly dict
shape is enforced across all layers:

```
{
    "id":       str,    # stable dot-namespaced identifier
    "issue":    str,    # concise human-readable description
    "severity": "low|medium|high|critical",
    "layer":    str,    # detector label
    "details":  dict,   # structured, explainable fields
}
```

Chain-of-custody extensions (added Dec 18, 2026) attach three additional fields
to each finding when the ingest path supplies them:

- `source_filename` -- original filename as uploaded or harvested
- `matter_id` -- Legistar or agency matter identifier
- `legistar_file_num` -- Legistar file number for agenda-item traceability

### 2.2 Inference Dependencies

| Component | Dependency | Notes |
|---|---|---|
| Anomaly detectors | Pure Python + regex | No GPU required |
| RAG pipeline | Ollama (local) + TF-IDF index | odia-v4 GGUF deployed Dec 8, 2026 |
| odia_legal LangGraph | LangGraph + tool wrappers | 15 @tool entries in DETECTOR_TOOLS |
| Hybrid retriever | BGE-M3 + BM25 + bge-reranker-v2-m3 | Day 2/3 artifacts |
| Three-tier memory | SQLite (working, episodic, archival) | Day 9 artifact |
| Evaluation harness | HeuristicJudge + OllamaJudge | 7-metric scorecard |

### 2.3 Storage Dependencies

- Primary DB: SQLite (`oraculus_audit.db`) in WAL mode (commit 80d9db2)
- Vector index: `data/vectors/*.npy` and `*.pkl` (gitignored, rebuilt from corpus)
- Model artifacts: `D:\ODIA\models\*.gguf` (gitignored, local deployment)

---

## 3. S.A.B.E.R. Merkle Architecture

S.A.B.E.R. (Secure Audit Blockchain Evidence Repository) provides
tamper-evident provenance anchoring for ODIA audit artifacts.

### 3.1 Cryptographic Scheme

S.A.B.E.R. uses a hybrid signature scheme:

- **Post-quantum layer**: ML-DSA-87 (CRYSTALS-Dilithium FIPS 204, security level 5)
- **Classical layer**: Ed25519 (RFC 8032)
- **Hybrid binding**: Both signatures are computed over the same message digest.
  A verifier must accept both to treat a certificate as valid.

The dual-layer design ensures forward security: a classical break does not
invalidate the ML-DSA-87 chain, and a quantum break does not invalidate the
Ed25519 audit trail for pre-quantum evidence.

### 3.2 Merkle Construction

Leaves of the S.A.B.E.R. Merkle tree are SHA-256 digests of individual
ODIA anomaly findings, serialized as canonical JSON (keys sorted,
no trailing whitespace).

Internal nodes are computed as:

```
H(left || right)   where H = SHA-256
```

The current production Merkle root (Phase 1 anchor, Dec 2026 epoch):

```
00b16be764a7b9d9...
```

This root is embedded in the Phase 1 Guardian Group ceremony transcript
and must match the root recomputed from the committed finding corpus
before any expert submission is finalized.

### 3.3 Anchoring Protocol

1. ODIA generates a batch of anomaly findings from a completed audit run.
2. Each finding is serialized to canonical JSON and hashed to a SHA-256 leaf.
3. The Merkle tree is built bottom-up and the root is recorded.
4. The root digest is signed under both ML-DSA-87 and Ed25519 by the
   operator key registered with the Guardian Group (see Section 4).
5. The signed root plus the leaf-to-root path for each finding constitutes
   the S.A.B.E.R. evidence certificate for that finding.

---

## 4. Guardian Group Threshold-Crypto State

### 4.1 Purpose

The Guardian Group is the multi-party key custodianship scheme that controls
the S.A.B.E.R. signing key. No single operator can produce a valid S.A.B.E.R.
certificate unilaterally; a threshold quorum of Guardians must co-sign.

This design prevents unilateral evidence fabrication and ensures that
the audit record survives compromise of any individual key holder.

### 4.2 Scheme Parameters

- **Threshold scheme**: Shamir Secret Sharing over a prime field (t-of-n)
- **Current parameters**: t = 2, n = 3 (two-of-three quorum required)
- **Key type**: The secret shares reconstruct the ML-DSA-87 signing key seed.
  Ed25519 key derivation uses a separate path from the same reconstructed seed.

### 4.3 Current Custodianship State (Dec 18, 2026)

| Role | Status |
|---|---|
| Guardian A (Operator) | Share held; signing ceremony available |
| Guardian B (Escrow) | Share held; offline cold storage |
| Guardian C (Reserve) | Share distribution pending Phase 2 |

Phase 2 (S.A.B.E.R. M2) targets SLH-DSA integration and a 3-of-5 Guardian
expansion. Target: Q1 2027 alongside the S1983 pre-filing window.

### 4.4 Ceremony Protocol

Before any evidence batch is submitted to a court or regulatory body:

1. Operator (Guardian A) assembles the batch and computes the Merkle root.
2. Operator requests a co-signature from Guardian B (escrow) via authenticated
   out-of-band channel.
3. Guardian B verifies the batch manifest and returns their share response.
4. Operator reconstructs the full signing key from the two shares.
5. Operator produces the dual hybrid signature (ML-DSA-87 + Ed25519).
6. The reconstructed key seed is immediately zeroized from memory.
7. The signed certificate is appended to the S.A.B.E.R. audit log.

---

## 5. Chain-of-Custody Protocols

### 5.1 Document Ingestion Provenance

Every document ingested into ODIA is assigned a stable `document_id`
(the stem of the uploaded filename) and a SHA-256 hash of its raw bytes.
These are recorded in the `_FILES` in-memory store and persisted to the
`MeshExecutionJob` DB table on audit completion.

The chain-of-custody fields introduced Dec 18, 2026 extend each finding:

| Field | Source | Purpose |
|---|---|---|
| `source_filename` | Upload filename or Legistar harvest name | Ties finding to its originating file |
| `matter_id` | Legistar matter ID or doc metadata | Ties finding to the agenda matter |
| `legistar_file_num` | Legistar file number field | Ties finding to the specific filing |

These fields are populated by `_flatten_findings()` in
`interface/routes/upload.py` using data from the document metadata dict
and the file registration record.

### 5.2 Matter-Level Query

The `/api/v1/matter/{matter_id}` endpoint (added Dec 18, 2026) allows
retrieval of all findings linked to a specific Legistar matter ID.
It scans both the in-memory job store and the DB fallback, so findings
from prior server sessions remain discoverable.

### 5.3 Audit Trail Integrity

The full chain-of-custody for a finding runs:

```
Legistar portal / uploaded file
  --> SHA-256 hash on ingest (oraculus_audit.db)
    --> ODIA detector layer (anomaly dict with source_filename, matter_id)
      --> _flatten_findings (chain-of-custody fields attached)
        --> _persist_upload_document (persisted to DB)
          --> S.A.B.E.R. Merkle leaf (finding hash)
            --> Guardian Group co-signature (hybrid ML-DSA-87 + Ed25519)
              --> Evidence certificate (litigation-grade artifact)
```

No link in this chain is mutable after the Guardian Group ceremony.
Any post-ceremony modification to a finding is detectable by recomputing
the Merkle root and comparing against the signed certificate.

---

## 6. Cross-References

- S1983 V4.0 -- operative legal memorandum citing detector names
- ROADMAP_PROGRESS.md -- Dec 17, 2026 platform state and blocker inventory
- `src/oraculus_di_auditor/interface/routes/upload.py` -- chain-of-custody implementation
- `src/oraculus_di_auditor/tools/detector_tools.py` -- DETECTOR_TOOLS registry (15 entries)
- `docs/synthesis/ODIA_Roadmap_Opus_Handoff_Dec17_2026.md` -- strategic synthesis

---

*Issued by ODIA Platform Operations. Effective Dec 18, 2026.*
