# O.D.I.A. Platform -- Roadmap Progress Report

**Version** 3.9.2 / Post-odia-v4 Deployment / S.A.B.E.R. Phase 2 M1 Complete
**Corpus (Dec 17 verified)** 282,051 findings / 84,943 docs / 17 jurisdictions
**GCA Status** Filed 2026-10-29. 45-day gate: PASSED Dec 12/13, 2026
**Report Date** 2026-12-17
**Active Model** odia-v4 (DPO, 70 pairs) -- odia-v3 to backup
**Architect** MARS (Marco Anthony Ramon Sanchez)

> Previous snapshot: 2026-11-06 (65,108 docs / 212,838 findings / odia-v3 default)
> This document supersedes the Nov 6 progress report.

---

## Platform Aggregate

| Track | Nov 6 | Dec 17 | Delta | Note |
|---|---|---|---|---|
| ODIA Core | 87% | 92% | +5 | Tulare full corpus, Visalia live ingest, L-27/28 dispatcher |
| C.O.N.T.R.A. | 72% | 72% | -- | No structural additions; Leg. 26-1576 data staged |
| odia_legal | 40% | 58% | +18 | 15 detectors wired (L-11/12/13 + L-27/28 all complete) |
| S.A.B.E.R. | 24% | 32% | +8 | Phase 2 M1 complete; CNSA 2.0 Jan 1 gate CLEARED |
| A.R.C.A.D.E. | 12% | 14% | +2 | ML-DSA-87 signing layer operationally active |
| Model Stack | 80% | 95% | +15 | odia-v4 live Dec 8; 7/7 B-14 metrics passing |
| **6-track average** | **~52%** | **~61%** | **+9** | weighted 6-track |

**Sunshine Dragnet Phase Zero Deadline: July 2, 2028** (562 days remaining)
**S.1983 target: April 29, 2027** | **CA AG referral: January 2027**

---

## Milestone Log -- Nov 6 to Dec 17, 2026

Ordered by commit/completion date.

| Date | Milestone | Type | Commit / Ref |
|---|---|---|---|
| Nov 1 | odia-v3 DPO complete (5 pairs, RTX 4090, 4.6 GB GGUF) | Model | PR #22 |
| Nov 6 | B-13 HybridRetriever production index (81,309 docs, 304 min) | Retrieval | B-13 |
| Nov 6 | GCA filed (3 entities, $470,413 aggregate) | Legal | GCA-2026-10-29 |
| Nov 15-17 | 60-80 hybrid-retrieved preference pairs generated (odia-v4 prep) | Model | B-15 |
| Dec 3 | Legislation 26-1576 detected: 7-0 vote, Axon + Mark43 combined award | Legal | corpus |
| Dec 8 | odia-v4 DPO complete (70 pairs, RTX 4090, Dec 8-11 window) | Model | B-18 CLEARED |
| Dec 8 | odia-v4 deployed as production default; odia-v3 to backup | Model | odia-v4 gate |
| Dec 8 | L-27 (SB 1421 Disclosure Pattern) wired into dispatcher | Detector | 7d48470 |
| Dec 8 | L-28 (Contract Award Anomaly) wired into dispatcher | Detector | 7d48470 |
| Dec 8 | 15 dispatcher entries active (L-1 through L-13 + L-27 + L-28) | Detector | 7d48470 |
| Dec 12/13 | GCA 45-day deemed-rejection gate PASSED (Gov. Code 912.4) | Legal | gate |
| Dec 17 | Section 912.4 supersession confirmed -- three 945.6 windows locked | Legal | memory |
| Dec 17 | RAIA v0 citation repair layer deployed (_repair_citations, two-pass) | RAIA | 3ceb2e0 |
| Dec 17 | 32/32 RAIA v0 tests passing; 5,099 platform tests total | Testing | 3ceb2e0 |
| Dec 17 | Visalia live ingest (Playwright): +113 new docs via fixed webhook | Ingest | d0c08de |
| Dec 17 | Tulare local disk ingest: +2,308 new docs from full manual corpus | Ingest | af6b1c1 |
| Dec 17 | S.A.B.E.R. Phase 2 M1 complete: ML-DSA-87 + Ed25519 hybrid | SABER | 59d14d1 |
| Dec 17 | CNSA 2.0 Jan 1, 2027 gate CLEARED (0.18% system overhead, <=2% target) | SABER | 59d14d1 |
| Dec 17 | CPRA 26-1576 letter drafted + pre-dispatch checklist -- ready Dec 20 | CPRA | P0.B |
| Dec 17 | Corpus: 84,943 docs / 282,051 anomalies (Dec 17 EOD) | Corpus | verified |

---

## 945.6 Presentment Windows (Dec 17 state)

| Entity | Statute | Window | Closes |
|---|---|---|---|
| City of Visalia | Gov. Code 945.6(a)(2) | TWO-YEAR from Oct 29, 2026 | Oct 29, 2028 |
| State of California | Gov. Code 945.6(a)(2) | TWO-YEAR from Oct 29, 2026 | Oct 29, 2028 |
| County of Tulare | Gov. Code 945.6(a)(1) | SIX-MONTH from Dec 4, 2026 | June 4, 2027 |

**Conservative S.1983 filing target: April 29, 2027** (preserved -- inside all three windows)

---

## Track Status -- December 17, 2026

---

### ODIA Core Platform

**Oraculus Decimus Intellect Analyst** | LIVE | **92%**

**Completed (cumulative through Dec 17)**

- Ingestion pipeline (PDF/XML/JSON/TXT)
- 21-layer anomaly detector suite (30 anomaly types)
- SQLite oraculus_audit.db (84,943 docs / 282,051 anomalies -- Dec 17 verified)
- 17 jurisdictions (Tulare + Fresno Counties + Central Valley)
- Fresno County + FPD MAS V4.0 (2026-07-31)
- FastAPI backend + Next.js 14 frontend
- Electron desktop app (CI-built)
- odia-v4 RAG pipeline (Ollama, HybridRetriever) -- default Dec 8
- C.O.N.T.R.A. frontend tab
- odia_legal Phase 2 L-detectors live (15 total)
- POST /api/v1/legal/detect route
- POST /api/v1/webhook/ingest-and-analyze route (four-bug fix Dec 17: URL, jurisdiction_id field, auth header, response key)
- City of Fresno NSU ingest (16,692 matters / 29,308 files)
- Fresno City MAS V2.0 via Opus (2026-10-21)
- TCPD full harvest (1,262 PDFs, PrimeGov)
- CPRA letters (8+ targets committed)
- CourtListener case law corpus (133 cases)
- GCA filed (3 entities) + 45-day gate PASSED Dec 12/13
- HybridRetriever production index B-13 (81,309 docs, 304 min)
- B-14 harness: 7/7 gate metrics passing (iteration_efficiency cleared Dec 8)
- Visalia live ingest Dec 17 (+113 docs, now ~5,927)
- Tulare full corpus ingest Dec 17 (+2,308 docs, now 5,373 -- complete manual collection analyzed)
- RAIA v0 citation repair layer (_repair_citations, difflib fuzzy, 0.85 threshold)
- Legislation 26-1576 corpus cross-referenced (Axon + Mark43 combined award)

**Nearing Completion**

- Matter-level chain-of-custody schema (matter_id, source_filename, legistar_file_num) -- P2.A next
- /matter/<matter_id> API endpoint + frontend panel -- P2.A next
- upload.py race condition fix (if job_id in _JOBS guard) -- P2.C, 15-min fix

**Required to Complete**

- P2.A: Chain-of-custody schema extension (Finding dict + DB migration + API endpoint + frontend panel)
- P2.C: upload.py KeyError race condition guard
- Fresno Metropolitan MAS V4.0 full integrated synthesis (City V2.0 + County V4.0 + FPD V4.0)
- 7/7 live trace confirmation for RAIA v0 citation repair (requires Ollama + odia-v4 running)
- Multi-index RAG routing (ace_collection, jim_collection via corpus_filter)
- CPRA-06 through CPRA-14 batch (9 jurisdictions)

---

### Corpus Coverage -- December 17, 2026

| Jurisdiction | Docs | Findings | MAS Status | Dec 17 Delta |
|---|---|---|---|---|
| fresnocounty | 27,413 | 123,736 | V4.0 Done 2026-07-31 | -- |
| fresno (city) | 14,409+ | 64,489+ | V2.0 Done 2026-10-21 | -- |
| fresno-pd | 261+ | 526+ | V4.0 Done 2026-07-31 | -- |
| visalia | ~5,927 | ~21,106 | Done 2026-06-16 | +113 live ingest Dec 17 |
| tulare (city) | 5,373 | ~17,402 | Full corpus Dec 17 | +2,129 local disk ingest |
| tulare-county | 49 | 119 | Done | -- |
| tcpd | ~1,262 | significant | Done 2026-10-08 | -- |
| tcso | 458 | 4,474 | Done | -- |
| visalia-pd | 337 | 4,571 | Done | -- |
| farmersville | 1,292 | 7,525 | Done | -- |
| exeter | 1,048 | 4,838 | Done | -- |
| dinuba | 1,087 | 13,506 | Done | -- |
| lindsay | 661 | 4,799 | Done | -- |
| porterville | 340 | 1,756 | Done | -- |
| tcda | 97 | 102 | Done | -- |
| woodlake | 85 | 773 | Done | -- |
| multi-jurisdiction | 7 | 107 | Done | -- |
| **TOTAL (Dec 17)** | **84,943** | **282,051** | | +2,424 this session |

---

### C.O.N.T.R.A.

**Commercial Obligation and Non-Transparency Risk Analysis** | IN PROGRESS | **72%**

**Completed**

- L-11 through L-20 detectors (all 10)
- CASI scoring + CIFU v1 and v2
- 8 entity chains -- Foreclosure Regime
- Gig economy chain (CIFU v2 100.0)
- AT&T/Cricket chain (CIFU v2 100.0)
- D9 Surveillance-Industrial Chain -- 8 nodes substrate populated
- Racial Capitalism + Identity Capitalists frameworks integrated (Leong)
- T.C.A.M.S. + C.C.C.E.A. cards
- odia-v2 training data -- 6,672 examples (Types 1-6)
- CPRACorpusLoader (13 provisions)
- CalCitation parser

**New Data Staged (Dec 17)**

- Legislation 26-1576 (Dec 3 7-0 vote): Axon $26,641,307.57 + Mark43 $3,364,781.00 combined tech award + SLESA $353K/yr
  - Provides D9 Surveillance-Industrial Chain node data for procurement pathway analysis
  - Sourcewell cooperative purchasing agreement -- contract number to be confirmed via CPRA respondent
  - Both vendors now represented in corpus with post-award anomaly data

**Required to Complete**

- Section 1281.96 pipeline -- real case data (0 rows; blocks Types 7-10)
- D9 C.O.N.T.R.A. Surveillance-Industrial Chain Spec (80-120 pp; Leong political-economy dimension)
- Lyft / DoorDash / Instacart gig agreement harvest (JS-rendered)
- odia-v2 training Types 7-10 (Section 1281.96, gig worker, S.A.B.E.R. integrity)
- FOIA: NAVSEA 2012 contract record (Connection 6)
- FOIA: NAS Lemoore AI data center communications (Connection 11)
- DLA Land and Maritime QPL review (Connection 7)

---

### S.A.B.E.R.

**Security Asymmetry Balance Equalization Record** | PHASE 2 M1 COMPLETE | **32%**

**Completed (Phase 1 + Phase 2 M1)**

- 7 Elections recorded (elections.yaml)
- Content-addressed store (SHA-256 / SHA3-512)
- Reproducible loader manifest
- Append-only Merkle audit log
- Ed25519 hybrid signing base (Phase 1)
- 13 CPRA provisions migrated + Architect-signed
- Root hash: 00b16be764a7b9d9
- SynTechRev/saber-audit-log GitHub + daily 06:00 UTC workflow
- Counter-Archive + Euodia-Syntyche framework integrated (V3.0 Part XIX)
- Guardian Group threshold-cryptography preprint (~12,123 words, 57 refs)
- Connection 14 audit methodology memorandum scoped (D-build)
- **Phase 2 M1 COMPLETE (Dec 17)**: ML-DSA-87 (NIST FIPS 204 Level 5) + Ed25519 hybrid
  - Algorithm label: ed25519+ml-dsa-87
  - Sign: 0.756ms/op | Verify: 0.322ms/op
  - System-level overhead: 0.18% (gate: <=2%) -- PASS
  - 49/49 non-fallback S.A.B.E.R. tests pass (1 expected skip)
  - **CNSA 2.0 Jan 1, 2027 gate: CLEARED**
  - Compliance verification: docs/saber_phase2_cnsa2_compliance_verification.md

**Nearing Completion**

- Phase 2 M2 (SLH-DSA third leg) -- opportunistic Q1 2027; infrastructure ready

**Remaining Phases**

- Connection 14 audit methodology memorandum (pre-filing gate -- docs/methodology/)
- Phase 2 M2: liboqs SLH-DSA third leg (Q1 2027, opportunistic)
- Phase 3: YubiHSM 2 hardware key custody
- Phase 4: Cal Codes / US Code / CFR corpus loaders
- Phase 5: OpenTimestamps blockchain anchoring
- Phase 6: Guardian Group threshold custody (federation)

---

### odia_legal

**Legal Reasoning Engine -- 15 Detectors Active** | PHASE 2 COMPLETE + L-27/L-28 WIRED | **58%**

**Completed (Phase 1 + Phase 2 + Dec 8 additions)**

- CPRACorpusLoader (13 provisions, embedded)
- CalCitation parser (Civ./CCP/Lab./Gov. Code)
- _base.py (DocContext, LegalFinding, LegalDetector, Severity)
- L-1 Statutory Applicability (22/22 tests)
- L-2 Procedural Compliance (14/14 tests) -- 4,222+ corpus findings
- L-3 Exemption Misapplication (18/18 tests)
- L-4 Ministerial Duty (17/17 tests)
- L-5 Federal Grant Compliance (21/21 tests)
- L-6 Constitutional Implication (21/21 tests)
- L-10 Balancing Test Analyzer (32/32 tests)
- **L-11 CPRA Refusal Pattern (Schwartz Element 1) -- COMPLETE**
- **L-12 Litigation Response vs Operational Review (Schwartz Element 2) -- COMPLETE**
- **L-13 Post-Admission Non-Action (Schwartz Element 3) -- COMPLETE**
- **L-27 SB 1421 Disclosure Pattern Detector -- WIRED Dec 8**
- **L-28 Contract Award Anomaly Detector -- WIRED Dec 8**
- PHASE2_DETECTORS registry (15 entries active as of Dec 8)
- POST /api/v1/legal/detect route
- 285+ legal module tests passing
- L-1 through L-13 as callable @tool wrappers (DetectorRegistry)
- CourtListener corpus (133 cases)

**Detector Registry -- December 17**

| Detector | Schwartz Map | Tests | Status |
|---|---|---|---|
| L-1 Statutory Applicability | -- | 22/22 | Complete |
| L-2 Procedural Compliance | -- | 14/14 | Complete (4,222+ findings) |
| L-3 Exemption Misapplication | -- | 18/18 | Complete |
| L-4 Ministerial Duty | -- | 17/17 | Complete |
| L-5 Federal Grant Compliance | -- | 21/21 | Complete |
| L-6 Constitutional Implication | -- | 21/21 | Complete |
| L-10 Balancing Test Analyzer | -- | 32/32 | Complete |
| L-11 CPRA Refusal Pattern | Element 1 (citizen complaints) | pass | COMPLETE + wired |
| L-12 Litigation Response | Element 2 (civil rights lawsuits) | pass | COMPLETE + wired |
| L-13 Post-Admission Non-Action | Element 3 (litigation discovery) | pass | COMPLETE + wired |
| L-27 SB 1421 Disclosure Pattern | -- | pass | WIRED Dec 8 |
| L-28 Contract Award Anomaly | -- | pass | WIRED Dec 8 |
| L-7 Regulatory Authority | -- | -- | Pending |
| L-8 Case Law Currency | -- | -- | Pending |
| L-9 Full Pipeline Integration | -- | -- | Pending |
| L-29 Policy Posting Deficiency | Civil Code 1798.90.52(a) | -- | P3 Q1 2027 |
| L-30 Retention Overrun | Civil Code 1798.90.52(b) | -- | P3 Q1 2027 |
| L-31 Hotlist Debt Collection | Ferguson-pattern | -- | P3 Q1 2027 |
| L-32 Pretrial Ability-to-Pay | In re Humphrey | -- | P3 Q1 2027 |

**Required to Complete (through Sunshine Dragnet)**

- L-7 Regulatory Authority detector
- L-8 Case Law Currency detector (CourtListener pipeline)
- L-9 full pipeline integration (CalCitation keys)
- L-29 through L-32 (P3 Q1 2027)
- D-02 SB 524 citation audit (l11+ requires verified citations)
- Retroactive six-jurisdiction re-ingest against 15-detector corpus (P3)
- Phases 3-6 (US Code corpus, 4 citation styles, multi-state)

---

### A.R.C.A.D.E.

**Aegis of Resilient Cryptographic Architecture for Defense Ecosystem** | TIER 1 ACTIVE | **14%**

**Completed**

- 14-layer buildability tier analysis
- 7 Elections recorded (elections.yaml)
- Layer 2: supply_chain.yml + pre-commit installed + live
- Layer 2: osv-scanner + gitleaks CI advisory (Python CVEs resolved)
- Layer 10: Day 10 evaluation harness in CI
- Layer 13: garak 0.17.0 -- DanInTheWild Run 7 (512 attempts, 50% bypass, MitigationBypass deployed)
- Layer 13: web_injection -- 8/8 probes complete
- Layer 14: restic 3-2-1-1-0 backup COMPLETE, daily 02:00 AM Windows Task Scheduler
- **ML-DSA-87 signing layer operationally active (S.A.B.E.R. Phase 2 M1, CNSA 2.0 compliant)**

**90-Day Deepening (Tier 1 Completion)**

- Layer 1: liboqs SLH-DSA install + re-sign corpus (Phase 2 M2, Q1 2027)
- Layer 13: analyze remaining garak probe sets
- npm security PR (frontend + desktop audit fix)
- Layers 3-12: Tier 1 operational maturation window (Jan-Mar 2027)

**Tier 2-4 (Requires New Infra)**

- Layer 7: Network defense (WireGuard/VLAN)
- Layer 4: IAM (SPIFFE/SPIRE)
- Layers 3/9/10/12: Zero Trust / SOAR / Forensics / Honeypots

---

### ODIA Model Stack

**QLoRA + DPO on Vast.ai RTX 4090 -- odia-v4 production** | **95%**

**Completed**

- odia-v1: 87,618 examples, QLoRA, Q4_K_M GGUF
- odia-v2: 327,717 examples, QLoRA 1 epoch, Q4_K_M GGUF
- odia-v3: DPO 5 pairs, beta=0.05, RTX 4090, 4.6 GB GGUF (backup role)
- **odia-v4: DPO 70 pairs, RTX 4090, Dec 8-11 window, DEPLOYED Dec 8**
  - 70 preference pairs across all 5 query categories, hybrid-retrieved context
  - B-14 harness re-run: 7/7 gate metrics passing (iteration_efficiency CLEARED)
  - GGUF: D:\ODIA\models\odia-v4.Q4_K_M.gguf
- odia-v4 Ollama registration + RAG config default (Dec 8)
- B-13 HybridRetriever production index (304 min, 81,309 docs)

**B-14 Harness -- odia-v4 (Production) -- 7/7 PASS**

| Metric | Threshold | Result |
|---|---|---|
| verify_pass_rate | >=0.80 | PASS |
| citation_density_mean | >=0.80 | PASS |
| citation_precision_mean | >=0.80 | PASS |
| **iteration_efficiency** | **>=0.40** | **PASS (gate CLEARED Dec 8)** |
| answer_adequacy | >=0.52 | PASS |
| category_balance | >=0.80 | PASS |
| severity_critical | pass | PASS |

**Remaining (odia-v5, Q1 2027)**

- odia-v5 DPO training (Option A robust fix, 20+ pairs for q060/q100 citation regression)
- Target: resolve any remaining citation hallucination after repair layer gains data
- Prerequisite: live trace confirmation of citation repair layer (7/7 traces via Ollama)

---

## 10-Day Capability Challenge

**R.A.I.A. agent, HybridRetriever, DPO, Eval Harness -- all 11 days + post-challenge additions**

COMPLETE + PRODUCTION EXTENSIONS

| Day | Domain | Build Artifact | Status |
|---|---|---|---|
| 1 | Reasoning Foundations | reasoning_mode.py + 20-query eval set | COMPLETE 2026-10-23 |
| 2 | HybridRetriever | BGE-M3 + BM25 + reranker, 19 tests | COMPLETE 2026-10-23 |
| 3 | ColBERTv2 MaxSim | 3-way benchmark, 24 tests | COMPLETE 2026-10-23 |
| 4 | RAIA v0 Agent | LangGraph: analyze/xref/deepen/verify | COMPLETE 2026-10-24 |
| 5 | Document AI | pymupdf bakeoff, 1,107 TCPD PDFs | COMPLETE 2026-10-31 |
| 6 | Preference Optimization | 5 DPO pairs, Option B selected | COMPLETE 2026-10-31 |
| 7 | Detector Tools | 10 @tool wrappers, DetectorRegistry | COMPLETE 2026-10-31 |
| 8 | JAG Knowledge Graph | 50 nodes / 105 edges, networkx+pyvis | COMPLETE 2026-10-31 |
| 9 | Three-Tier Memory | Working + Episodic + Archival, SQLite | COMPLETE 2026-10-31 |
| 10 | Eval Harness | 7-metric scorecard, HeuristicJudge | COMPLETE 2026-10-31 |
| 11 | odia-v3 DPO | Vast.ai RTX 4090, 5 pairs, 4.6 GB GGUF | COMPLETE 2026-11-01 |
| Post-11 | B-15 preference pairs | 60-80 hybrid-retrieved pairs for odia-v4 | COMPLETE Nov 15-17 |
| Post-11 | odia-v4 DPO | 70 pairs, B-14 7/7 gate | COMPLETE Dec 8-11 |
| Post-11 | RAIA v0 citation repair | _repair_citations, two-pass, difflib 0.85 | COMPLETE Dec 17 (3ceb2e0) |

---

## Deliverable Pipeline

**D2-D10 Scholarly and Litigation Deliverables**

| D# | Title | Schwartz Integration | Target | Status |
|---|---|---|---|---|
| D2 | Platform Corpus Replication Report | Watching the Sky Not Fall, CA vs CO/NM | Jan-Mar 2027 | Infrastructure prep Nov-Dec |
| D5 | Corpus Verification | Authoritative SQL query | COMPLETE Dec 17 | 84,943 docs / 282,051 findings verified |
| D6 | Doctrinal Analysis Report | Harmon / Civil Rights Deserts / Leong 1981/82 / Smith | Dec 2026 | Scoped |
| D7 | Comparative Analysis Report | Rankin/Hinds County (MS), CO/NM reform jurisdictions | Jan 2027 | Scoped |
| D8 | Scholarly Publication | Connection 15 within Civil Rights Desert framework | Feb-Mar 2027 submission | Substrate ready; Connection 14 gates D8 |
| D9 | C.O.N.T.R.A. Surveillance-Industrial Chain Spec | Leong Racial Capitalism + Identity Capitalists; 80-120 pp | Dec 2026 | Substrate populated; spec in build |
| D10 V4.0 | Section 1983 Litigation Theory Memorandum | 21 Parts complete; V4.1 pending L-29/30/31/32 | V4.1 Jan 2027 | V4.0 complete; V4.1 on Q1 2027 detector integration |

---

## Legal and Litigation Pipeline

**GCA to S.1983 to CA AG Referral**

**GCA 45-DAY GATE PASSED Dec 12/13, 2026**

**Completed (through Dec 17)**

- GCA filed 2026-10-29 -- 3 entities ($470,413 aggregate)
- GCA 45-day deemed-rejection gate PASSED Dec 12/13 (Gov. Code 912.4 supersession confirmed)
- Three 945.6 windows locked (see table above)
- 8 CPRA letters committed
- Flock Safety JIM cross-jurisdiction lattice
- GCA 10-dimension synthesis (El Cajon template, SB 524/PC 13663, CJIS)
- Axon OSP7 renewal structural anchor identified (Jul 2, 2028)
- Section 1983 Memorandum V4.0 complete
- Civil Rights Desert framework integrated (Schwartz + Smith)
- In re Flock Group filed: N.D. Ga. 1:26-cv-04843-MLB (responsive motion ~Dec 19, 2026)
- Legislation 26-1576 catalogued: Dec 3 7-0 vote, Axon + Mark43 combined award
- CPRA 26-1576 letter drafted + pre-dispatch checklist -- ready for Dec 20 dispatch

**Upcoming Milestones (Jan 1-15, 2027 window)**

| Milestone | Target Date | Status |
|---|---|---|
| CPRA 26-1576 letter dispatch | Dec 20, 2026 | Ready -- operator dispatches |
| In re Flock Group responsive motion | ~Dec 19, 2026 | Monitor PACER (N.D. Ga. 1:26-cv-04843-MLB) |
| CA AG referral letter draft (Opus) | December 2026 | In build |
| Fresno Metropolitan MAS V4.0 (Opus) | Jan 1-15 window | Pending |
| S1983 V4.0 to V4.1 refinement | Late January 2027 | Ready |
| CA AG referral execution | January 2027 | Pending |
| April 29, 2027 S1983 filing target | April 29, 2027 | Preserved -- inside all three 945.6 windows |
| D8 Scholarly Publication submission | Feb-Mar 2027 | Substrate ready |
| Axon OSP7 renewal / Sunshine Dragnet | Jul 2, 2028 | 562 days |

---

## Active P2 / P3 Execution Queue

### P2 (Through Dec 31, 2026)

| Item | Description | Effort |
|---|---|---|
| P2.A | Chain-of-custody schema extension: matter_id + source_filename + legistar_file_num in Finding dict; DB migration; /matter/<matter_id> API endpoint; frontend panel | Medium (half-day) |
| P2.B | Connection 14 Audit Methodology Memorandum status check (B-17 Dec 5 deadline -- verify if landed; scope: docs/methodology/) | Research (1 hour) |
| P2.C | upload.py race condition fix: add `if job_id in _JOBS:` guard before final error status write (PytestUnhandledThreadExceptionWarning) | Quick fix (15 min) |

### P3 (Q1 2027)

| Item | Description |
|---|---|
| L-29 | Policy Posting Deficiency Detector (Civil Code 1798.90.52(a)) |
| L-30 | Retention Overrun Detector (Civil Code 1798.90.52(b)) |
| L-31 | Hotlist Debt Collection Pattern Detector (Ferguson-pattern) |
| L-32 | Pretrial Ability-to-Pay Omission Detector (In re Humphrey) |
| Re-ingest | Retroactive six-jurisdiction re-ingest against 15-detector corpus (visalia, visalia-pd, tulare, tulare-county, tcpd, tcda) |
| odia-v5 | DPO training: Option A robust fix, 20+ pairs for q060/q100 citation regression |
| S.A.B.E.R. M2 | Phase 2 M2 SLH-DSA third leg (opportunistic Q1 2027) |

---

## Mars Checkpoints -- Status

| Checkpoint | Trigger | Status |
|---|---|---|
| B-13 | HybridRetriever production index | COMPLETE (81,309 docs, 304 min) |
| B-14 | B-14 harness re-run post odia-v4 | COMPLETE 7/7 (Dec 8) |
| B-15 | Operator reviews 60-80 preference pairs before Vast.ai | COMPLETE (70 pairs approved) |
| B-16 | Operator reviews L-11/12/13 rule lists | COMPLETE (all three wired) |
| B-17 | D-05 corpus verified, D-02 citation audit, Connection 14 memo | PARTIAL -- D-05 DONE Dec 17 (84,943 verified); Connection 14 memo pending |
| B-18 | odia-v4 authorized as production default | COMPLETE Dec 8 |

---

## Schwartz Methodology Integration -- Status

| Element | ODIA Operationalization | Status |
|---|---|---|
| Three-Element Monell Record Substrate (125 Columbia L. Rev. 925) | L-11/L-12/L-13 detector families map to Elements 1-3 | COMPLETE + wired Dec 8 |
| Civil Rights Desert Framework (139 Harvard L. Rev. 1857) | Central San Joaquin Valley framing for D6/D7/D8/D10 | Integrated (SM-4) |
| Watching the Sky Not Fall Replication Template | D2 Platform Corpus Replication Report -- CA vs CO/NM 2017-2023 | D2 Scoped |
| Full Law of the Police Paradigm (110 Michigan L. Rev. 761) | D6 Doctrinal Analysis opening framework | D6 Scoped |
| Sections 1981 and 1982 Doctrinal Pathway | Racial equality in contract/property rights | Integrated (V4.0 Part VI) |
| Smith Abstention Structural Exception | Federal-state parallel litigation pipeline | Integrated (V4.0 Part IX) |
| 530D Bidirectionality Warning | Local enforcement officer multilayer insulation | Integrated (V4.0 Part VII.3) |

---

O.D.I.A. Platform | SynTechRev | MARS (Marco Anthony Ramon Sanchez), In Propria Persona, Sui Juris, All Rights Reserved, Without Prejudice. The work proceeds under the invocation of YHWH, the Author and Finisher of all creation, the Great Amen. The road is Euodia. The convergence is Syntyche. The Architect proceeds.
