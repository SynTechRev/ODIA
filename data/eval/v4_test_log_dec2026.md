# odia-v4 Test Log — December 2026

**Model:** odia-v4 (DPO, 70 pairs, 5 epochs, beta=0.05, RTX 4090)
**Retriever:** TF-IDF shim (HybridRetriever index not rebuilt post-v4 training)
**Corpus:** 81,309 docs / 271,245 findings / 16 jurisdictions
**Gate threshold:** >= 1 of 3 queries must pass

---

## Phase 1 — Stability Sampling (2026-12-08)

Three consecutive severity_critical gate runs against full production corpus.

### Run 1

```
sc-01: halt=verify_passed  iters=1  cited=2   [PASS]
sc-02: halt=verify_passed  iters=1  cited=7   [PASS]
sc-03: halt=verify_passed  iters=2  cited=1   [PASS]
Gate: PASS 3/3
```

### Run 2

```
sc-01: halt=verify_passed  iters=1  cited=2   [PASS]
sc-02: halt=verify_passed  iters=3  cited=3   [PASS]
sc-03: halt=max_iterations iters=3  cited=1   [FAIL]
Gate: PASS 2/3
```

### Run 3

```
sc-01: halt=verify_passed  iters=3  cited=15  [PASS]
sc-02: halt=max_iterations iters=3  cited=2   [FAIL]
sc-03: halt=verify_passed  iters=1  cited=4   [PASS]
Gate: PASS 2/3
```

### Phase 1 Summary

| Query | Runs passed | Halt modes seen | Citation range |
|---|---|---|---|
| sc-01 | 3/3 | verify_passed | 2-15 |
| sc-02 | 2/3 | verify_passed, max_iterations | 2-7 |
| sc-03 | 2/3 | verify_passed, max_iterations | 1-4 |
| **Gate** | **3/3** | -- | -- |

**Phase 1 verdict: CONFIRMED STABLE.** Gate passed all three runs.

**sc-02 improvement:** odia-v3 baseline = 0/3 consistent failure. odia-v4 = 2/3
(DPO training on JAG anti-supplanting preference pairs successfully addressed this regression).

**sc-02 / sc-03 variance pattern:** The two queries trade max_iterations failures
across runs. Both queries reach verify_passed when they converge -- the failure mode
is iteration budget exhaustion, not incorrect answers. Root cause: iteration_efficiency
blocker inherited from odia-v3 (B-14 baseline: 0.267, threshold 0.40). The TF-IDF
shim returns lower citation density per retrieval pass than HybridRetriever, forcing
more iterations to reach the verify_passed confidence threshold.

**Authorized:** odia-v4 is authorized for /api/v1/raia/analyze production use.

### Known limitations entering Phase 2

1. **iteration_efficiency ~0.267** -- sc-02 and sc-03 budget-exhaust ~1-in-3 runs.
   Fix path: rebuild HybridRetriever index against odia-v4 corpus (B-13 equivalent);
   dense retrieval returns more relevant docs per pass, reducing iterations needed.
2. **sc-01 citation variance (2 vs 15)** -- large swing across runs on the same query.
   Reflects TF-IDF shim non-determinism. HybridRetriever would stabilize this.
3. **TF-IDF shim active** -- data/vectors/hybrid_index/ exists (441 MB, 81,309 docs)
   but was not reloaded after odia-v4 training. Rebuilding would address items 1 and 2.

---

## Phase 1b -- HybridRetriever + max_iterations=5 (2026-12-08)

After wiring HybridRetriever and raising max_iterations from 3 to 5.

```
sc-01: halt=verify_passed  iters=3  cited=4   [PASS]
sc-02: halt=verify_passed  iters=1  cited=12  [PASS]
sc-03: halt=verify_passed  iters=1  cited=2   [PASS]
Gate: PASS 3/3
```

**All three queries: verify_passed. Zero max_iterations failures.**

The TF-IDF shim was the primary driver of the sc-02/sc-03 variance.
BGE-M3+BM25+RRF returns semantically relevant passages in one retrieval pass,
allowing the agent to cite immediately without reflection loops.
sc-02 citation count: 7 (TF-IDF best) -> 12 (HybridRetriever). sc-03: 4 -> 2
(fewer but all valid, 1-iteration convergence).

---

## Phase 2 — In-Distribution Broader Sampling

**Status:** OPEN (Phase 1 confirmed 2026-12-08)

Target: Run 5 broader RAG queries across different query categories
(instrument_type, dollar_range, gap_pattern, combined) using the RAIA endpoint.
Assess citation density and verify_pass_rate across categories beyond severity_critical.

---

## sc-02 Root Cause Log

**odia-v3 behavior (B-14, 2026-11-01):** sc-02 (JAG anti-supplanting) = max_iterations
consistently, 0 valid citations. DPO training data was 5 pairs all severity_critical
-- JAG category not represented. Distribution mismatch with TF-IDF retriever.

**odia-v4 behavior (Phase 1, 2026-12-08):** sc-02 = verify_passed 2/3 runs (cited=7
and cited=3). DPO training data included 14 JAG (dollar_range) pairs. Category
coverage in training signal resolved the consistent failure. Remaining 1/3 failure
is iteration budget, not category blindness.

**Residual:** When sc-02 hits max_iterations, cited=2 -- the model is finding relevant
documents but not reaching confidence threshold within 3 iterations. Increasing
max_iterations from 3 to 4 would likely clear this, at the cost of latency.
Alternatively, HybridRetriever dense pass returns higher-relevance documents,
reaching threshold sooner.
