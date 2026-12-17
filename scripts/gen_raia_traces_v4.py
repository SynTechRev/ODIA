#!/usr/bin/env python3
"""Generate fresh RAIA traces using odia-v4 for eval harness re-run.

Loads the saved HybridRetriever index (data/vectors/hybrid_index) and
runs the same five Day-4 test queries through the RAIA loop with the
odia-v4 LLM. Saves output to data/eval/raia_v4_traces.jsonl, then
optionally re-runs the eval harness gate.

Usage:
    python -I scripts/gen_raia_traces_v4.py
    python -I scripts/gen_raia_traces_v4.py --out data/eval/raia_v4_traces.jsonl
    python -I scripts/gen_raia_traces_v4.py --no-eval
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from oraculus_di_auditor.agents.raia_v0 import (  # noqa: E402
    RAIAState,
    analyze_node,
    cross_reference_node,
    deepen_node,
    finalize_node,
    verify_node,
)
from oraculus_di_auditor.llm_providers import OllamaProvider  # noqa: E402
from oraculus_di_auditor.retrieval.hybrid import HybridRetriever  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("gen_raia_traces_v4")

HYBRID_INDEX_DIR = REPO_ROOT / "data" / "vectors" / "hybrid_index"
MODEL_DIR = REPO_ROOT / "models"

TEST_QUERIES = [
    {
        "query_id": "q020",
        "category": "instrument_type",
        "query": "fiscal agreement with signature compliance gap",
    },
    {
        "query_id": "q040",
        "category": "dollar_range",
        "query": "unsigned agreement large dollar amount signature finding",
    },
    {
        "query_id": "q060",
        "category": "severity_critical",
        "query": "critical unsigned agreement instrument",
    },
    {
        "query_id": "q080",
        "category": "gap_pattern",
        "query": "signature gap pattern instrument finding 10",
    },
    {
        "query_id": "q100",
        "category": "combined",
        "query": "city clerk compliance unsigned instrument review",
    },
]


def run_raia_loop(
    query: str,
    retriever: HybridRetriever,
    provider: OllamaProvider,
    corpus_ids: set[str],
    max_iterations: int = 3,
    confidence_threshold: float = 0.75,
) -> RAIAState:
    """Run the RAIA analyze/xref/deepen/verify loop without LangGraph."""
    state: RAIAState = {
        "query": query,
        "max_iterations": max_iterations,
        "confidence_threshold": confidence_threshold,
        "iteration": 0,
        "sub_questions": [],
        "analytical_angle": "",
        "retrieved_passages": [],
        "citation_pool": [],
        "deepened_findings": "",
        "confidence": 0.0,
        "citation_validity": {},
        "verification_notes": "",
        "reflection": None,
        "final_answer": "",
        "halt_reason": "",
        "trace": [],
    }

    for _ in range(max_iterations):
        state = analyze_node(state, provider)
        state = cross_reference_node(state, retriever, k=10)
        state = deepen_node(state, provider)
        state = verify_node(state, corpus_ids)

        should_stop = (state["iteration"] >= max_iterations) or (
            state["reflection"] is None
        )
        if should_stop:
            break

    state = finalize_node(state)
    return state


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate RAIA traces with odia-v4")
    parser.add_argument(
        "--out", type=Path, default=REPO_ROOT / "data" / "eval" / "raia_v4_traces.jsonl"
    )
    parser.add_argument("--max-iterations", type=int, default=3)
    parser.add_argument("--confidence-threshold", type=float, default=0.75)
    parser.add_argument(
        "--no-eval",
        action="store_true",
        help="Skip running eval harness after generation",
    )
    args = parser.parse_args()

    if not HYBRID_INDEX_DIR.exists():
        logger.error("Hybrid index not found at %s", HYBRID_INDEX_DIR)
        return 1

    logger.info("Loading HybridRetriever from %s", HYBRID_INDEX_DIR)
    retriever = HybridRetriever(model_dir=MODEL_DIR, use_reranker=False)
    retriever.load(HYBRID_INDEX_DIR)
    logger.info("Loaded %d documents into retriever", len(retriever._doc_ids))

    corpus_ids = set(retriever._doc_ids)
    logger.info("Corpus has %d unique document IDs", len(corpus_ids))

    provider = OllamaProvider(model="odia-v4")
    if not provider.is_available():
        logger.error(
            "Ollama is not available. Start Ollama and ensure odia-v4 is registered."
        )
        return 1
    logger.info("Ollama provider ready (model=odia-v4)")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    traces_written = 0

    with open(args.out, "w", encoding="utf-8") as fout:
        for q_spec in TEST_QUERIES:
            query_id = q_spec["query_id"]
            category = q_spec["category"]
            query = q_spec["query"]

            logger.info("Running query %s (%s): %s", query_id, category, query)
            t_start = time.monotonic()

            state = run_raia_loop(
                query=query,
                retriever=retriever,
                provider=provider,
                corpus_ids=corpus_ids,
                max_iterations=args.max_iterations,
                confidence_threshold=args.confidence_threshold,
            )

            latency = time.monotonic() - t_start
            logger.info(
                "  %s: halt=%s iterations=%d confidence=%.4f latency=%.1fs",
                query_id,
                state["halt_reason"],
                state["iteration"],
                state["confidence"],
                latency,
            )

            record = {
                "run_date": datetime.now(UTC).isoformat(),
                "query_id": query_id,
                "category": category,
                "query": query,
                "halt_reason": state["halt_reason"],
                "iterations": state["iteration"],
                "final_confidence": state["confidence"],
                "citation_validity": state["citation_validity"],
                "final_answer": state["final_answer"],
                "trace": state["trace"],
                "latency_sec": round(latency, 2),
            }
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")
            fout.flush()
            traces_written += 1

    logger.info("Wrote %d traces to %s", traces_written, args.out)

    if args.no_eval:
        return 0

    logger.info("Running eval harness on new traces...")
    from oraculus_di_auditor.eval.harness import EvalHarness, HeuristicJudge

    scorecard_path = args.out.parent / "severity_critical_gate_odia_v4_live.json"
    harness = EvalHarness(judge=HeuristicJudge(), max_iterations=args.max_iterations)
    scorecard = harness.run_from_traces(args.out)
    harness.print_scorecard(scorecard)
    harness.save_scorecard(scorecard, scorecard_path)
    logger.info("Scorecard saved to %s", scorecard_path)
    logger.info("Gate: %s", scorecard.verdict)
    return 0 if scorecard.gate_passed else 1


if __name__ == "__main__":
    sys.exit(main())
