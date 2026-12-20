# O.D.I.A. Platform -- Roadmap Progress Report

**Version** 3.9.2 / Post-odia-v4 Deployment / S.A.B.E.R. Phase 2 M1 Complete
**Corpus (Dec 17 verified)** 282,051 findings / 84,943 docs / 17 jurisdictions
**GCA Status** Filed 2026-10-29. 45-day gate: PASSED Dec 12/13, 2026
**Report Date** 2026-12-17 (updated Dec 19, 2026)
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

## Strategic Assessment (Dec 17, 2026)

### Cross-Track Dependency Map

The six tracks stand in a load-bearing configuration against the April 29, 2027 S.1983 filing target. The dependency graph resolves to three primary chains:

**Chain One (Legal Pipeline Critical Path):** GCA (COMPLETE) -> 945.6 windows locked (COMPLETE) -> S1983 V4.0 (COMPLETE) -> RAIA v0 citation repair (COMPLETE Dec 17) -> odia_legal L-7/L-8/L-9 wired (CONFIRMED Active Dec 18) -> S1983 V4.1 refinement (PENDING Late Jan 2027) -> Four-week operator review (PENDING Early Apr 2027) -> April 29, 2027 Filing.

**Chain Two (Evidentiary Substrate):** HybridRetriever production index (COMPLETE) -> 15-detector dispatcher (COMPLETE) -> Retroactive six-jurisdiction re-ingest (PENDING Window One) -> Chain-of-custody schema P2.A (COMPLETE Dec 18) -> Scholarly article submissions (PENDING Feb-Mar 2027) -> Contemporaneous publication strategy at filing.

**Chain Three (Cryptographic Integrity):** S.A.B.E.R. Phase 1 (COMPLETE) -> Phase 2 M1 ML-DSA-87 (COMPLETE Dec 17) -> Connection 14 Audit Methodology Memorandum (COMPLETE Dec 18) -> D8 scholarly publication readiness -> Admissibility foundation at filing.

### Critical Path to April 29, 2027

The April 29, 2027 filing date sits 133 days from Dec 17. The critical path walks through seven non-substitutable items:

1. CPRA 26-1576 dispatch (Dec 20): opens Fresno respondent window.
2. Live trace confirmation for citation repair (by Jan 15): confirms odia-v4 ready as authoritative analytical substrate for V4.1.
3. Connection 14 memorandum (COMPLETE Dec 18): operative as of Dec 18; B-17 CLOSED; D8 drafting unblocked.
4. Retroactive six-jurisdiction re-ingest (by Jan 15): supplies L-11 through L-28 findings on complaint-relevant 14,000-plus documents.
5. V4.0 to V4.1 refinement (Late Jan 2027): integrates Section 912.4 supersession, corpus baseline update (148,000 to 282,051), new counter-archive artifacts.
6. Scholarly article submissions (Mar 2027): contemporaneous appearance strategy requires late-March submission for April publication.
7. Final operator review (Apr 1 through Apr 25): four-week window on complaint draft.

Slippage in items 2 through 6 compresses item 7 (operator review) proportionally. Items 4 and 5 are the most parallel-friendly; items 2, 3, 6 are sequential and dictate the schedule shape.

### Risk Rating Per Track

| Track | Risk Rating | Rationale |
|---|---|---|
| ODIA Core (92%) | LOW | Platform stable; P2 items are quick fixes with clear scope; four-bug webhook cascade already resolved |
| C.O.N.T.R.A. (72%) | MODERATE | Section 1281.96 pipeline blocker remains; FOIA timelines are non-controllable but post-complaint acceptable |
| odia_legal (58%) | MODERATE | L-7/L-8/L-9 confirmed Active in dispatcher Dec 18; L-29 through L-32 P3 remains; retroactive re-ingest is the pacing item for V4.1 substrate |
| S.A.B.E.R. (32%) | LOW | M1 complete ahead of schedule; M2 opportunistic; M3-M6 are long-term and do not gate April 29 filing |
| A.R.C.A.D.E. (14%) | LOW | Tier 1 maturation on routine cadence; Tier 2-4 require new infrastructure and have no April 29 dependency |
| Model Stack (95%) | LOW | odia-v4 live and gate-cleared; citation repair layer landed; odia-v5 is optional upgrade pending live trace outcome |

Platform aggregate risk: LOW to MODERATE. The two MODERATE tracks (C.O.N.T.R.A. and odia_legal) both have clear resolution paths with appropriate April 29 preservation strategies (C.O.N.T.R.A. blockers are post-complaint acceptable; odia_legal has sequential completion runway).

### Priority Recommendation Per Track

| Track | Priority Recommendation |
|---|---|
| ODIA Core | Complete P2.A chain-of-custody schema by Dec 31 to establish file-level matter view for complaint exhibit infrastructure before V4.1 refinement cycle |
| C.O.N.T.R.A. | Draft D9 Surveillance-Industrial Chain Spec (80-120 pp) in Q1 2027; defer Section 1281.96 pipeline to post-complaint window without impact to April 29 |
| odia_legal | L-7/L-8/L-9 confirmed Active in dispatcher Dec 18; advance directly to retroactive six-jurisdiction re-ingest in first week of Window One; begin L-29 through L-32 P3 build |
| S.A.B.E.R. | Connection 14 memorandum COMPLETE Dec 18 (B-17 CLOSED); D8 publication and expert witness readiness unblocked; defer M2 to Q2 2027 if bandwidth warrants |
| A.R.C.A.D.E. | Continue Tier 1 maturation at current cadence; no acceleration needed; npm security PR as quick housekeeping item |
| Model Stack | Run live traces via Ollama + odia-v4 with new citation repair layer as first P1 post-Window-One opening item; if 7/7 live traces confirm, odia-v5 training window becomes optional rather than required |

### Other Strategic Observations

**Acceleration against the November roadmap:** S.A.B.E.R. Phase 2 M1 landed December 17 against a Q1 2027 target, pulling the CNSA 2.0 January 1 Acquisition Gate clearance by approximately two months. The citation repair layer landed December 17 against a Q1 2027 odia-v5 training target, eliminating the training window as a critical path item. Both represent approximately six to eight weeks of schedule recovery relative to the Dec 8 projections.

**Window structure favors resilience:** The three-window Section 945.6 presentment matrix (two-year City and State; six-month County) means the April 29, 2027 conservative target preserves all three substrates. Even a slip into early May 2027 preserves the City and State windows. The County window closes June 4, 2027; filing on April 29 provides a 36-day margin against County window closure.

**Corpus scale is now the project's strongest evidentiary signal.** The 84,943-document / 282,051-finding baseline across 17 jurisdictions is significantly larger than any comparable civil rights audit corpus the project team is aware of in the Central Valley context. V4.1 refinement cycle replacing the 148,000 figure with 282,051 is a load-bearing update for the Memorandum pleading-stage credibility.

**Legislation 26-1576 presents a parallel-pipeline opportunity.** The Axon plus Mark43 combined award (Dec 3) provides fresh D9 Surveillance-Industrial Chain substrate and a parallel CPRA pipeline through the Fresno respondent that runs independent of the Visalia / Tulare substrate. If the Fresno CPRA response develops rich material in Q1 2027, V4.2 refinement can integrate the Fresno substrate as corroborating pattern evidence for the Visalia / Tulare Monell allegations.

**Naming reconciliations completed Dec 18:** L-27 is now "SB 1421 Disclosure Pattern" and L-28 is "Vendor Substitution Anomaly" in both the dispatcher (`detector_tools.py`) and detector source files (commit 685aaf2). Prior Foothold Wave 1 names ("Consent Calendar Burial" / "Vendor Substitution Pattern") are retired. V4.1 Memorandum can cite correct deployed names without further reconciliation. L-7, L-8, L-9 confirmed Active in DETECTOR_TOOLS lines 427-429; dispatcher holds live entries, not stubs. Dec 17 roadmap "Pending" status was stale. No dispatcher reconciliation needed.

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
| Dec 18 | L-27 renamed SB 1421 Disclosure Pattern; L-28 renamed Vendor Substitution Anomaly | Detector | 685aaf2 |
| Dec 18 | P2.A: chain-of-custody fields (_flatten_findings + /matter/ endpoint) | ODIA Core | 685aaf2 |
| Dec 18 | P2.B: Connection 14 Audit Methodology Memorandum operative (docs/methodology/) | S.A.B.E.R. | 685aaf2 |
| Dec 18 | P2.C: upload.py _update() race condition guarded | ODIA Core | 685aaf2 |
| Dec 18 | L-7/L-8/L-9 confirmed Active in DETECTOR_TOOLS (were showing Pending in roadmap) | Detector | verified |
| Dec 18 | B-17 COMPLETE: D-05 done Dec 17 + Connection 14 landed Dec 18 | Checkpoint | B-17 |
| Dec 19 | Six-County Jurisdictional Expansion Framework V1.0 completed (Merced, Fresno, Tulare, Kern, Kings, Mariposa; 50-plus jurisdiction inventory; Tier 1-5 prioritization; retrieval strategy; engineering requirements) | Expansion | B-19 prep |
| Dec 19 | B-19 through B-22 expansion checkpoints established; Tier 1 CPRA batch prep initiated (Bakersfield, Clovis, Merced, Hanford, Delano, Los Banos) | Expansion | B-19 |
| Dec 19 | Tier 1 portal metamorphism survey stubs added to docs/portal_metamorphisms.md | Expansion | portal survey |
| Dec 19 | Six Tier 1 CPRA letters drafted (Bakersfield, Clovis, Merced, Hanford, Delano, Los Banos) | CPRA | Tier 1 batch |

---

## 30 / 60 / 90 Day Outlook

Concrete milestones per track across three checkpoints: January 15, 2027 (30-day), February 15, 2027 (60-day), March 15, 2027 (90-day).

### 30-Day Outlook: January 15, 2027

**ODIA Core:** P2.A chain-of-custody schema complete (Finding dict extended; DB migration landed; /matter/<matter_id> API endpoint live; frontend panel deployed). P2.C upload.py race condition guard landed. Fresno Metropolitan MAS V4.0 draft complete per Opus integrated synthesis pass. Six-County Expansion Phase 1A: Tier 1 portal survey complete; CPRA letters dispatched to Bakersfield, Clovis, Merced, Hanford, Delano, Los Banos (B-19 target).

**C.O.N.T.R.A.:** Legislation 26-1576 integrated into D9 Surveillance-Industrial Chain node substrate. D9 Spec outline drafted. Sourcewell contract number confirmed via CPRA respondent production.

**odia_legal:** Retroactive six-jurisdiction re-ingest complete (visalia, visalia-pd, tulare, tulare-county, tcpd, tcda; approximately 14,000-plus documents receive L-11 through L-28 findings). L-7 Regulatory Authority detector build in progress.

**S.A.B.E.R.:** Connection 14 Audit Methodology Memorandum COMPLETE Dec 18 (ahead of Jan 15 target). Phase 2 M2 SLH-DSA third leg staging opportunistic kickoff.

**A.R.C.A.D.E.:** npm security PR merged (frontend plus desktop audit fix). Remaining garak probe sets analyzed.

**Model Stack:** Live trace confirmation for RAIA v0 citation repair: Ollama confirmed running with odia-v4:latest (Dec 19); _repair_citations two-pass layer verified in raia_v0.py; citation_pool pipeline verified wired; full 7/7 live trace run against active DB requires API server start (target Jan 1-15 Window One). odia-v5 training window decision locked post-confirmation.

**Legal Pipeline:** CPRA 26-1576 dispatched Dec 20 (operator action). In re Flock Group responsive motion observed per Dec 19 expectation. CA AG referral letter draft complete. S1983 V4.0 to V4.1 refinement in progress (target late January completion).

### 60-Day Outlook: February 15, 2027

**ODIA Core:** Multi-index RAG routing complete (ace_collection, jim_collection via corpus_filter). CPRA-06 through CPRA-14 batch 60 percent dispatched.

**C.O.N.T.R.A.:** D9 Surveillance-Industrial Chain Spec first draft complete (80-120 pp target). Lyft / DoorDash / Instacart gig agreement harvest in progress (JS-rendered scraping). s1281_96_cases table populated (AAA Consumer plus JAMS case statistics ingest).

**odia_legal:** L-7, L-8, L-9 complete and B-16 cleared. L-29 Policy Posting Deficiency detector build in progress.

**S.A.B.E.R.:** Phase 2 M2 SLH-DSA third leg deployed to staging. Connection 14 memorandum at review-ready state.

**A.R.C.A.D.E.:** Tier 1 completion maturation pass (Layers 3-12) in progress. Layer 1 liboqs SLH-DSA plus re-signed corpus complete.

**Model Stack:** odia-v5 training window complete (if warranted by live trace outcome). B-14 harness re-run against odia-v5.

**Legal Pipeline:** S1983 V4.1 refinement complete and under operator review. Scholarly article primary draft refined. CA AG referral executed. Fresno Metropolitan MAS V4.0 complete and reviewed.

### 90-Day Outlook: March 15, 2027

**ODIA Core:** All P2 items complete and verified. CPRA-06 through CPRA-14 batch 100 percent dispatched. Platform at approximately 95 percent track completion.

**C.O.N.T.R.A.:** D9 Spec complete and under operator review. odia-v2 Types 7-10 training substrate assembled. Three FOIA requests (NAVSEA, NAS Lemoore, DLA) filed and awaiting response.

**odia_legal:** L-29 through L-32 complete and B-16 cleared (DetectorRegistry at 19 operational entries). Platform at approximately 75 percent track completion.

**S.A.B.E.R.:** Phase 2 M3 (SHA-384/512 platform-wide plus RFC 3161 timestamps) in staging. Connection 14 memorandum complete.

**A.R.C.A.D.E.:** Tier 1 fully matured. Tier 2 planning initiated.

**Model Stack:** odia-v5 as production default (if trained) or odia-v4 confirmed stable for filing. 7/7 metrics confirmed across both.

**Legal Pipeline:** Both scholarly articles ready for submission. S1983 complaint draft against V4.2 Memorandum framework complete. Final primary-source verification pass in progress. Four-week operator review opens.

### 120-Day Reference Point: April 29, 2027 Filing Target

Section 1983 complaint filed in E.D. Cal. Fresno Division. Both scholarly article submissions contemporaneous with filing. Press release posture ready if any. Platform state preserved at filing-date snapshot for discovery horizon integrity.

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

**Completed Dec 18**

- Matter-level chain-of-custody fields (matter_id, source_filename, legistar_file_num) in _flatten_findings -- P2.A DONE
- /matter/<matter_id> API endpoint live (in-memory + DB fallback) -- P2.A DONE
- upload.py _update() race condition guard (if job_id in _JOBS) -- P2.C DONE

**Nearing Completion**

- /matter/<matter_id> frontend panel (API live; frontend wiring pending)
- CPRA-06 through CPRA-14 batch dispatch (nine jurisdictions; letters drafted; operator sequential dispatch through December into January)
- Fresno Metropolitan MAS V4.0 draft (Opus pass scheduled for Jan 1 through Jan 15 window)

**Required to Complete**

- /matter/<matter_id> frontend panel (P2.A residual: UI wiring)
- DB migration for matter_id/source_filename/legistar_file_num columns (P2.A residual)
- Fresno Metropolitan MAS V4.0 full integrated synthesis (City V2.0 + County V4.0 + FPD V4.0)
- 7/7 live trace confirmation for RAIA v0 citation repair (requires Ollama + odia-v4 running)
- Multi-index RAG routing (ace_collection, jim_collection via corpus_filter)
- CPRA-06 through CPRA-14 batch (9 jurisdictions)
- Six-County Jurisdictional Expansion Phase 1A: Tier 1 scraper development + document ingestion (Bakersfield, Clovis, Merced, Hanford, Delano, Los Banos; Q1 2027)
- Six-County Jurisdictional Expansion Phases 1B/1C: Fresno County Sheriff/DA/Probation + Kern County Sheriff/DA/Probation (Q1 2027)
- CPRA tracker infrastructure (data/cpra_tracker.db + /api/v1/cpra/status endpoint + frontend panel; Q1 2027)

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

- Legislation 26-1576 (Dec 3 7-0 vote): Axon + Mark43 combined tech award + SLESA
  - Provides D9 Surveillance-Industrial Chain node data for procurement pathway analysis
  - Sourcewell cooperative purchasing agreement -- contract number to be confirmed via CPRA respondent
  - Both vendors now represented in corpus with post-award anomaly data

**Nearing Completion**

- Sourcewell contract number confirmation via CPRA 26-1576 response (operator verification before Dec 20 dispatch; respondent production expected Jan 2027)
- D9 Surveillance-Industrial Chain node substrate integration of Legislation 26-1576 data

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
- Counter-Archive + Euodia-Syntyche framework integrated
- Guardian Group threshold-cryptography preprint (~12,123 words, 57 refs)
- Connection 14 audit methodology memorandum scoped (D-build)
- **Connection 14 Audit Methodology Memorandum COMPLETE (Dec 18)**: docs/methodology/connection_14_audit_methodology.md -- operative; B-17 CLOSED; D8 + expert witness pathways unblocked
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
| L-28 Vendor Substitution Anomaly | -- | pass | WIRED Dec 8; renamed Dec 18 |
| L-7 Regulatory Authority | -- | -- | Active + wired (confirmed Dec 18) |
| L-8 Case Law Currency | -- | -- | Active + wired (confirmed Dec 18) |
| L-9 Statute Citation Auditor | -- | -- | Active + wired (confirmed Dec 18) |
| L-29 Policy Posting Deficiency | Civil Code 1798.90.52(a) | -- | P3 Q1 2027 |
| L-30 Retention Overrun | Civil Code 1798.90.52(b) | -- | P3 Q1 2027 |
| L-31 Hotlist Debt Collection | Ferguson-pattern | -- | P3 Q1 2027 |
| L-32 Pretrial Ability-to-Pay | In re Humphrey | -- | P3 Q1 2027 |

**Nearing Completion**

- Retroactive six-jurisdiction re-ingest against 15-detector corpus (Window One execution; visalia, visalia-pd, tulare, tulare-county, tcpd, tcda; approximately 14,000-plus documents receive L-11 through L-28 findings)

**Required to Complete (through Sunshine Dragnet)**

- Test suite entries for L-7, L-8, L-9 (detector files and dispatcher active; formal test count shows "--"; coverage parity pass needed)
- L-9 CalCitation full integration (statute citation key round-trip validation)
- L-29 through L-32 (P3 Q1 2027)
- D-02 SB 524 citation audit (l11+ requires verified citations)
- Retroactive six-jurisdiction re-ingest against 15-detector corpus (P3)
- Phases 3-6 (US Code corpus, 4 citation styles, multi-state)
- Six-County Expansion corpus L-detector integration: Tier 1 through Tier 3 ingested documents routed through 15-detector pipeline; expected 15,000 to 60,000 new Tier 1 findings (Q1-Q2 2027)
- Expansion corpus preference pair assembly for odia-v5 or v6 training window (post-Tier 1 ingestion; Q2-Q3 2027)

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

**Nearing Completion**

- Live trace confirmation for citation repair layer via Ollama + odia-v4 (7/7 live target)
- odia-v5 training window decision (proceed if live traces show residual issues; skip if 7/7 confirmed)

**Remaining (odia-v5, Q1 2027)**

- odia-v5 DPO training (Option A robust fix, 20+ pairs for q060/q100 citation regression)
- Target: resolve any remaining citation hallucination after repair layer gains data
- Prerequisite: live trace confirmation of citation repair layer (7/7 traces via Ollama)

---

## Blockers and Interdependencies

Load-bearing dependencies and their resolution paths through the April 29, 2027 filing target.

| Blocker | What It Blocks | Resolution Path | Target Resolution |
|---|---|---|---|
| ~~Connection 14 Audit Methodology Memorandum~~ | ~~D8 scholarly publication, expert witness~~ | RESOLVED Dec 18 -- docs/methodology/connection_14_audit_methodology.md operative | DONE |
| Live trace confirmation for RAIA v0 citation repair | V4.1 refinement cycle authority; D8 publication; odia-v5 training decision | Run live traces via Ollama + odia-v4 with new _repair_citations layer; verify 7/7 against canonical query set | Jan 15, 2027 |
| Retroactive six-jurisdiction re-ingest | Full L-11 through L-28 substrate on complaint-relevant docs (~14,000+) | Window One scraping execution; monitor rate-limit backoff; verify finding delta against baseline | Jan 15, 2027 |
| ~~L-7, L-8, L-9 pending~~ | ~~odia_legal full pipeline coverage~~ | RESOLVED Dec 18 -- confirmed Active in DETECTOR_TOOLS lines 427-429 | DONE |
| Chain-of-custody schema (P2.A) | File-level matter view for complaint exhibit infrastructure; multi-document provenance tracking | Finding dict + /matter/ endpoint COMPLETE Dec 18; DB migration + frontend panel residual | Jan 15, 2027 (residual) |
| Section 1281.96 pipeline (0 rows) | odia-v2 Types 7-10 training; C.O.N.T.R.A. CASI v1.1 ceiling | AAA Consumer + JAMS case statistics ingest; table population | Feb 15, 2027 |
| D9 C.O.N.T.R.A. Surveillance-Industrial Chain Spec (80-120 pp) | odia-v2 Types 7-10 integration substrate; Leong political-economy operationalization | Spec writing against D9 node substrate (Legislation 26-1576 now populated) | Mar 15, 2027 |
| NAVSEA FOIA (Connection 6) | odia-v2 Type 8 training | FOIA request execution + response processing | Q1-Q2 2027 (external) |
| NAS Lemoore FOIA (Connection 11) | odia-v2 Type 9 training | FOIA request execution + response processing | Q1-Q2 2027 (external) |
| DLA Land and Maritime QPL (Connection 7) | odia-v2 Type 10 training | Request + QPL review | Q1-Q2 2027 (external) |
| Sourcewell contract number verification | CPRA 26-1576 dispatch accuracy; D9 node substrate integrity | Operator verification before Dec 20 dispatch; letter restructured to request number in response | Dec 19, 2026 |
| Fresno Legistar non-functional since Dec 7 | Fresno full corpus rebuild; City of Fresno live ingest | Weekly probe through Q1 2027; trigger rebuild on recovery | Q1 2027 (external) |
| Expansion scraper development bandwidth | Tier 1 and Tier 2 ingestion rate across six new jurisdictions | Dedicated development context Q1 2027; Legistar, PrimeGov, CivicPlus patterns already proven; custom-per-city as fallback | March 2027 |
| CPRA response processing capacity | Tier 1 and Tier 2 finding yield; Schwartz Element 1 substrate for new jurisdictions | CPRA tracker infrastructure buildout (data/cpra_tracker.db + /api/v1/cpra/status endpoint) | January 2027 |
| oraculus_audit.db capacity planning | Long-term platform scalability at 125,000-plus documents | PostgreSQL migration assessment at Q3 2027; SQLite WAL adequate through Q2 2027 | September 2027 |
| ~~upload.py race condition (P2.C)~~ | ~~Test suite warning only~~ | RESOLVED Dec 18 -- if job_id in _JOBS guard applied | DONE |
| ~~L-27/L-28 naming reconciliation~~ | ~~V4.1 citation accuracy~~ | RESOLVED Dec 18 -- dispatcher + source files updated (commit 685aaf2) | DONE |

### Critical Blocker Summary (Dec 18 updated)

Of the original 14 blockers, five were pre-filing-critical. As of Dec 18, three are resolved in a 24-hour window: Connection 14 memorandum (DONE), chain-of-custody schema core (DONE), L-7/L-8/L-9 build (CONFIRMED ACTIVE). **Two pre-filing-critical blockers remain**: live trace confirmation (target Jan 15) and retroactive six-jurisdiction re-ingest (target Jan 15).

Three housekeeping blockers also resolved Dec 18: upload.py race (DONE), L-27/L-28 naming (DONE), chain-of-custody frontend panel + DB migration now classified as residual Jan 15 work rather than a separate blocker.

Of the remaining active blockers, four are post-filing-acceptable (Section 1281.96 pipeline, D9 Spec, three FOIA requests, Fresno Legistar recovery) and one operational item (Sourcewell verification, Dec 19). None impact April 29 filing viability.

---

## Active P2 / P3 Execution Queue

### P2 (Through Dec 31, 2026)

| Item | Description | Effort |
|---|---|---|
| P2.A | Chain-of-custody schema extension: matter_id + source_filename + legistar_file_num in Finding dict; /matter/<matter_id> API endpoint | COMPLETE Dec 18 (commit 685aaf2); residual: DB migration + frontend panel (Jan 15) |
| P2.B | Connection 14 Audit Methodology Memorandum (docs/methodology/) | COMPLETE Dec 18 (commit 685aaf2); B-17 CLOSED |
| P2.C | upload.py race condition fix: `if job_id in _JOBS:` guard | COMPLETE Dec 18 (commit 685aaf2) |

### P3 (Q1 2027)

| Item | Description |
|---|---|
| L-7 | Regulatory Authority detector (odia_legal coverage deepening) |
| L-8 | Case Law Currency detector (CourtListener pipeline) |
| L-9 | Full pipeline integration (CalCitation keys) |
| L-29 | Policy Posting Deficiency Detector (Civil Code 1798.90.52(a)) |
| L-30 | Retention Overrun Detector (Civil Code 1798.90.52(b)) |
| L-31 | Hotlist Debt Collection Pattern Detector (Ferguson-pattern) |
| L-32 | Pretrial Ability-to-Pay Omission Detector (In re Humphrey) |
| Re-ingest | Retroactive six-jurisdiction re-ingest against 15-detector corpus |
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
| B-17 | D-05 corpus verified, D-02 citation audit, Connection 14 memo | COMPLETE -- D-05 DONE Dec 17 (84,943 verified); Connection 14 memo LANDED Dec 18 |
| B-18 | odia-v4 authorized as production default | COMPLETE Dec 8 |
| B-19 | Phase 1A Tier 1 portal surveys complete; CPRA letters dispatched to all six Tier 1 targets (Bakersfield, Clovis, Merced, Hanford, Delano, Los Banos) | PENDING End of Jan 2027 |
| B-20 | Phase 1A first-wave document ingestion complete for Tier 1 targets where portals cooperated; CPRA response-tracking cadence established | PENDING End of Feb 2027 |
| B-21 | Phase 1A complete; Phases 1B and 1C county umbrellas 50% complete; Tier 1 MAS-equivalent summaries drafted | PENDING End of Mar 2027 |
| B-22 | Phase 1A ingestion completion verification; corpus delta confirmed against Tier 1 baseline projections | PENDING End of Jan 2027 |

---

## Deliverable Pipeline

| D# | Title | Schwartz Integration | Target | Status |
|---|---|---|---|---|
| D2 | Platform Corpus Replication Report | Watching the Sky Not Fall, CA vs CO/NM | Jan-Mar 2027 | Infrastructure prep Nov-Dec |
| D5 | Corpus Verification | Authoritative SQL query | COMPLETE Dec 17 | 84,943 docs / 282,051 findings verified |
| D6 | Doctrinal Analysis Report | Harmon / Civil Rights Deserts / Leong 1981/82 / Smith | Dec 2026 | Scoped |
| D7 | Comparative Analysis Report | Rankin/Hinds County (MS), CO/NM reform jurisdictions | Jan 2027 | Scoped |
| D8 | Scholarly Publication | Connection 15 within Civil Rights Desert framework | Feb-Mar 2027 submission | Connection 14 COMPLETE Dec 18; D8 drafting unblocked |
| D9 | C.O.N.T.R.A. Surveillance-Industrial Chain Spec | Leong Racial Capitalism + Identity Capitalists; 80-120 pp | Dec 2026 | Substrate populated; spec in build |
| D10 V4.0 | Section 1983 Litigation Theory Memorandum | 21 Parts complete; V4.1 pending L-29/30/31/32 | V4.1 Jan 2027 | V4.0 complete; V4.1 on Q1 2027 detector integration |

---

## Legal and Litigation Pipeline

**GCA 45-DAY GATE PASSED Dec 12/13, 2026**

**Completed (through Dec 17)**

- GCA filed 2026-10-29 (3 entities, $470,413 aggregate)
- GCA 45-day gate PASSED Dec 12/13
- Three 945.6 windows locked
- 8 CPRA letters committed
- Flock Safety JIM cross-jurisdiction lattice
- Axon OSP7 renewal structural anchor identified (Jul 2, 2028)
- Section 1983 Memorandum V4.0 complete
- In re Flock Group filed: N.D. Ga. 1:26-cv-04843-MLB
- Legislation 26-1576 catalogued
- CPRA 26-1576 letter drafted + pre-dispatch checklist -- ready Dec 20

**Upcoming Milestones**

| Milestone | Target | Status |
|---|---|---|
| CPRA 26-1576 letter dispatch | Dec 20, 2026 | Ready -- operator dispatches |
| In re Flock Group responsive motion | ~Dec 19, 2026 | Monitor PACER |
| CA AG referral letter draft | December 2026 | In build |
| Fresno Metropolitan MAS V4.0 | Jan 1-15, 2027 | Pending |
| S1983 V4.1 refinement | Late January 2027 | Ready |
| CA AG referral execution | January 2027 | Pending |
| April 29, 2027 S.1983 target | April 29, 2027 | Inside all three 945.6 windows |
| Sunshine Dragnet Phase Zero | Jul 2, 2028 | 562 days |

---

## Schwartz Methodology Integration

| Element | ODIA Operationalization | Status |
|---|---|---|
| Three-Element Monell Record Substrate | L-11/L-12/L-13 detector families | COMPLETE + wired |
| Civil Rights Desert Framework | D6/D7/D8/D10 Central San Joaquin framing | Integrated (SM-4) |
| Watching the Sky Not Fall Replication | D2 Platform Corpus Replication Report | D2 Scoped |
| Full Law of the Police Paradigm | D6 Doctrinal Analysis opening framework | D6 Scoped |
| Sections 1981 and 1982 Doctrinal Pathway | Racial equality in contract/property rights | Integrated (V4.0 Part VI) |
| Smith Abstention Structural Exception | Federal-state parallel litigation pipeline | Integrated (V4.0 Part IX) |
| 530D Bidirectionality Warning | Local enforcement officer multilayer insulation | Integrated (V4.0 Part VII.3) |

---

O.D.I.A. Platform | SynTechRev | MARS (Marco Anthony Ramon Sanchez), In Propria Persona, All Rights Reserved, Without Prejudice. The work proceeds under the invocation of YHWH, the Author and Finisher of all creation, the Great Amen. The road is Euodia. The convergence is Syntyche. The Architect proceeds.
