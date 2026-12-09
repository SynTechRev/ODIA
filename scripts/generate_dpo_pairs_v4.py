"""Generate odia-v4 DPO preference pairs using HybridRetriever context.

Generates 60-80 pairs across 5 query categories (q020/q040/q060/q080/q100).
Each pair is built from hybrid-retrieved corpus passages so the training signal
aligns with production retrieval (BGE-M3 + BM25).

Pair generation strategy:
  chosen: Anthropic API generates a response that explicitly cites retrieved doc_ids
  rejected: odia-v3 (Ollama) generates what the current model actually produces

This gives maximum signal: chosen is reliably high-quality; rejected is realistic.

Requirements:
  - HybridRetriever index on disk: data/vectors/hybrid_index/
  - BGE-M3 model: models/bge-m3/
  - ANTHROPIC_API_KEY env var (for chosen generation)
  - Ollama running with odia-v3 (for rejected generation)

Usage:
  python scripts/generate_dpo_pairs_v4.py
  python scripts/generate_dpo_pairs_v4.py --category q020 --count 16
  python scripts/generate_dpo_pairs_v4.py --all --dry-run
  python scripts/generate_dpo_pairs_v4.py --all --output data/preferences_v4.jsonl
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT / "src"))

_INDEX_DIR = _REPO_ROOT / "data" / "vectors" / "hybrid_index"
_MODEL_DIR = _REPO_ROOT / "models"
_DEFAULT_OUTPUT = _REPO_ROOT / "data" / "preferences_v4.jsonl"
_OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "odia-v3")
_OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
_TOP_K = 10
_MAX_PASSAGE_CHARS = 800


# ---------------------------------------------------------------------------
# Query templates per category
# ---------------------------------------------------------------------------

QUERY_TEMPLATES: dict[str, list[str]] = {
    "q020": [
        "surveillance technology contract compliance gaps",
        "ALPR license plate reader procurement documentation",
        "body-worn camera program agreement compliance",
        "federal grant agreement JAG COPS documentation",
        "Master Service Agreement surveillance vendor",
        "sole source waiver procurement instrument",
        "emergency purchase order surveillance equipment",
        "consent calendar instrument approval documentation",
        "unsigned surveillance contract instrument",
        "vendor contract renewal surveillance program",
        "interagency agreement surveillance data sharing",
        "amendment to surveillance technology contract",
        "municipal bond instrument fiscal compliance",
        "lease purchase agreement technology acquisition",
        "memorandum of understanding law enforcement technology",
        "cooperative agreement multi-agency surveillance program",
    ],
    "q040": [
        "contract value exceeding one million dollars compliance",
        "unsigned agreement large dollar amount signature gap",
        "fiscal instrument dollar threshold review",
        "high-value procurement without committee review",
        "contract amendment escalating dollar amounts",
        "multi-year contract total value compliance",
        "sole source waiver high dollar surveillance contract",
        "procurement exceeding competitive bid threshold",
        "contract renewal cumulative value governance",
        "dollar escalation vendor substitution pattern",
        "budget line item surveillance technology spending",
        "fiscal year commitment without authorization",
        "emergency purchase over procurement threshold",
        "technology contract total cost of ownership",
        "grant funding compliance dollar accountability",
        "appropriation authority fiscal instrument gap",
    ],
    "q060": [
        "critical compliance violation unsigned instrument",
        "critical severity surveillance procurement gap",
        "critical unsigned agreement fiscal instrument",
        "critical ALPR deployment without policy compliance",
        "critical JAG anti-supplanting violation finding",
        "critical body camera policy compliance gap",
        "critical AB 481 surveillance policy absence",
        "critical CJIS Security Addendum compliance gap",
        "critical federal grant documentation failure",
        "critical public records exemption misapplication",
        "critical Brown Act procedural violation",
        "critical signature authorization chain gap",
        "critical surveillance contract without governance review",
        "critical compliance failure law enforcement technology",
        "critical fiscal control gap procurement document",
        "critical policy non-compliance surveillance technology",
    ],
    "q080": [
        "recurring signature gap multiple documents same jurisdiction",
        "systematic CPRA exemption pattern across documents",
        "pattern of consent calendar burial surveillance items",
        "repeated outside counsel deflection CPRA requests",
        "ongoing AB 481 non-compliance pattern",
        "recurring JAG anti-supplanting documentation gap",
        "systematic absence of internal affairs review post-settlement",
        "pattern of unsigned instruments fiscal controls",
        "recurring ALPR deployment without policy documentation",
        "systematic Brown Act notice deficiency pattern",
        "pattern of vendor substitution without governance update",
        "recurring compliance gap across multiple procurement cycles",
        "systemic absence of competitive bidding surveillance contracts",
        "pattern of admission without corrective action",
        "recurring production gap in CPRA responses",
        "systematic non-disclosure pattern public records",
    ],
    "q100": [
        "critical surveillance contract unsigned missing policy compliance",
        "ALPR procurement multiple jurisdiction dollar threshold gap",
        "body camera program fiscal compliance critical findings pattern",
        "federal grant surveillance technology high value critical gap",
        "consent calendar burial high value surveillance critical",
        "vendor substitution capability preserved governance critical gap",
        "CPRA refusal pattern outside counsel high severity",
        "Monell liability pattern post-settlement non-action critical",
        "CJIS Security Addendum gap continued operations critical compliance",
        "surveillance policy adoption consent no engagement critical",
        "auto-renewing MSA no competitive process high value critical",
        "critical unsigned instrument recurring pattern fiscal jurisdiction",
        "combined ALPR constitutional fourth amendment gap pattern",
        "multi-jurisdictional surveillance deployment fiscal critical",
        "federal oversight gap surveillance technology grant critical",
        "systematic non-compliance pattern across all severity levels",
    ],
}

QUERY_TEMPLATES["q020"].extend(
    [
        "Flock Safety license plate reader contract instrument",
        "Axon body camera master service agreement compliance",
        "JAG grant award instrument documentation gap",
        "cooperative purchasing agreement surveillance technology",
        "no-bid sole source contract surveillance vendor",
        "technology lease agreement public safety compliance",
        "data processing agreement surveillance vendor instrument",
        "surveillance technology contract amendment instrument",
        "interoperability agreement law enforcement data sharing",
        "purchase order surveillance equipment undocumented",
        "blanket purchase agreement technology vendor compliance",
        "cloud services agreement law enforcement data instrument",
        "data retention agreement surveillance vendor compliance",
        "liability indemnification clause surveillance contract gap",
        "subcontract agreement surveillance prime vendor",
        "grant subaward agreement surveillance technology instrument",
        "task order against master contract surveillance compliance",
        "statement of work missing surveillance technology contract",
        "exhibits missing from base surveillance agreement",
        "addendum to surveillance contract unsigned instrument",
        "modification to surveillance agreement undocumented",
        "change order surveillance technology installation gap",
        "service agreement smart city surveillance network",
        "facial recognition agreement compliance instrument gap",
        "automated decision system agreement compliance instrument",
        "ALPR data sharing agreement missing instrument",
        "body worn camera evidence storage agreement compliance",
        "drone deployment authorization instrument gap",
        "real-time crime center integration agreement instrument",
        "predictive policing vendor agreement compliance gap",
        "ShotSpotter contract instrument compliance review",
        "FUSUS RTIC integration agreement instrument gap",
        "Skydio drone services agreement instrument compliance",
        "Mark43 RMS agreement instrument compliance gap",
        "Axon Evidence cloud services agreement instrument",
        "Motorola Solutions contract instrument compliance",
        "surveillance technology renewal instrument unsigned",
        "emergency purchase surveillance equipment instrument gap",
        "consent calendar surveillance contract instrument",
        "Master Service Agreement law enforcement surveillance",
    ]
)

QUERY_TEMPLATES["q040"].extend(
    [
        "contract exceeding five hundred thousand dollars compliance",
        "multi-year surveillance agreement total value threshold",
        "agreement value above procurement authorization limit",
        "contract amendment cumulative value exceeds original",
        "surveillance contract hidden total cost ownership",
        "fiscal year surveillance spending without authorization",
        "high-value technology contract consent calendar burial",
        "dollar threshold waiver surveillance procurement gap",
        "grant match requirement surveillance program compliance",
        "indirect cost rate surveillance grant compliance",
        "budget modification surveillance grant compliance gap",
        "reimbursement claim surveillance grant documentation",
        "cost allocation surveillance program documentation gap",
        "overhead charges surveillance contract compliance review",
        "supplemental appropriation surveillance technology gap",
        "unencumbered balance surveillance contract compliance",
        "expenditure report surveillance grant compliance gap",
        "questioned cost surveillance grant audit finding",
        "allowable cost surveillance grant compliance review",
        "carryover funds surveillance program authorization gap",
        "Axon contract value threshold procurement compliance",
        "Flock Safety contract dollar amount procurement review",
        "surveillance technology budget overrun compliance",
        "ALPR system total cost compliance threshold",
        "body camera program dollar compliance review",
        "surveillance contract value escalation pattern",
        "multi-vendor surveillance spending aggregate compliance",
        "surveillance grant drawdown fiscal compliance",
        "competitive bid threshold surveillance equipment gap",
        "sole source dollar justification surveillance contract",
        "surveillance contract line item compliance review",
        "technology acquisition fiscal control gap",
        "surveillance program operating budget compliance",
        "capital expenditure surveillance technology authorization",
        "lease versus purchase surveillance equipment compliance",
        "surveillance contract payment schedule compliance gap",
        "invoice compliance surveillance vendor payment",
        "change order dollar impact surveillance contract",
        "surveillance contract contingency fund compliance",
        "procurement card surveillance purchase compliance gap",
    ]
)

QUERY_TEMPLATES["q060"].extend(
    [
        "critical missing executive signature surveillance contract",
        "critical authorization absent high-value surveillance instrument",
        "critical policy adoption failure surveillance technology",
        "critical statutory violation surveillance deployment",
        "critical constitutional compliance gap ALPR deployment",
        "critical federal regulation non-compliance JAG grant",
        "critical state law violation surveillance technology",
        "critical internal control weakness surveillance program",
        "critical false certification federal surveillance grant",
        "critical material misrepresentation surveillance agreement",
        "critical omission surveillance technology AB 481 report",
        "critical willful CPRA violation surveillance records",
        "critical intentional Brown Act violation surveillance",
        "critical bad faith CPRA response surveillance records",
        "critical pattern of evasion public records surveillance",
        "critical Flock Safety contract missing authorization",
        "critical Axon MSA CJIS Security Addendum absence",
        "critical JAG supplanting violation unsigned instrument",
        "critical AB 481 non-adoption ALPR deployment",
        "critical CPRA exemption misapplication surveillance",
        "critical Monell liability pattern surveillance policy",
        "critical post-settlement non-compliance surveillance",
        "critical drone deployment without authorization",
        "critical real-time crime center integration policy gap",
        "critical surveillance data retention policy absence",
        "critical biometric data compliance gap surveillance",
        "critical Fourth Amendment compliance gap ALPR",
        "critical civil rights impact surveillance deployment",
        "critical community notification failure surveillance",
        "critical oversight mechanism absent surveillance program",
        "critical surveillance contract without board approval",
        "critical vendor background check compliance gap",
        "critical incident response plan absent surveillance",
        "critical data breach notification failure surveillance",
        "critical audit trail absent surveillance system",
        "critical access control compliance gap surveillance",
        "critical encryption compliance gap surveillance data",
        "critical personnel vetting gap surveillance vendor",
        "critical exit strategy absent surveillance contract",
        "critical data ownership clause missing surveillance",
    ]
)

QUERY_TEMPLATES["q080"].extend(
    [
        "systemic absence of privacy impact assessments surveillance",
        "recurring vendor-initiated contract changes without review",
        "pattern of emergency declarations surveillance procurement",
        "systematic avoidance of competitive bidding surveillance",
        "recurring consent calendar misuse high-value surveillance",
        "pattern of late CPRA responses surveillance records",
        "systematic failure to post surveillance technology policies",
        "recurring signature deficiency same vendor contracts",
        "pattern of incomplete exhibits surveillance agreements",
        "systematic absence of risk assessments surveillance program",
        "recurring failure to notify public surveillance deployment",
        "systematic absence of independent audits surveillance",
        "recurring no-bid justification same vendor surveillance",
        "pattern of contract splitting surveillance procurement",
        "systematic lack of community engagement surveillance",
        "recurring failure to report surveillance incidents",
        "pattern of delayed corrective actions surveillance",
        "systematic absence of sunset provisions surveillance",
        "recurring extension of surveillance contracts without review",
        "pattern of documentation backdating surveillance",
        "systematic absence of benchmark metrics surveillance",
        "recurring failure post-implementation review surveillance",
        "pattern of vendor dependency surveillance technology",
        "recurring Flock Safety documentation gap jurisdiction",
        "pattern of Axon contract compliance gaps multi-year",
        "systematic ALPR policy non-adoption across agencies",
        "recurring JAG compliance gap multiple grant cycles",
        "pattern of unsigned instruments fiscal year after year",
        "systematic CPRA denial pattern surveillance records",
        "recurring Brown Act deficiency surveillance agenda items",
        "pattern of Monell liability ignored across settlements",
        "systematic absence of civil rights review surveillance",
        "recurring data retention non-compliance surveillance",
        "pattern of unapproved vendor substitution surveillance",
        "systematic failure competitive re-bid surveillance contract",
        "recurring consent calendar burial surveillance contracts",
        "pattern of incomplete public records production surveillance",
        "systematic absence post-deployment review surveillance",
        "recurring compliance gap across procurement cycles surveillance",
        "pattern of outside counsel deflection surveillance records",
    ]
)

QUERY_TEMPLATES["q100"].extend(
    [
        "unsigned Flock Safety contract critical compliance multi-jurisdiction",
        "Axon MSA CJIS Security Addendum critical missing compliance",
        "JAG grant supplanting critical unsigned instrument fiscal",
        "AB 481 policy failure critical ALPR deployment compliance",
        "Sourcewell cooperative purchasing critical compliance gap",
        "CPRA exemption pattern critical surveillance records fiscal",
        "Brown Act violation critical surveillance agenda compliance",
        "Monell liability critical post-settlement surveillance gap",
        "drone deployment critical authorization policy gap",
        "FUSUS RTIC integration critical policy absence compliance",
        "Skydio contract critical missing authorization instrument",
        "Mark43 RMS critical data sharing agreement compliance",
        "Axon Evidence cloud critical CJIS compliance gap",
        "LPR hotlist critical civil rights compliance pattern",
        "facial recognition critical moratorium compliance gap",
        "real-time crime center critical data integration policy",
        "ALPR data retention critical compliance statutory gap",
        "BWC non-activation critical policy violation pattern",
        "surveillance data sharing critical privacy compliance gap",
        "surveillance technology AB 481 report critical omission",
        "consent calendar high-value surveillance critical compliance",
        "sole source waiver critical recurring pattern surveillance",
        "emergency purchase surveillance critical authorization gap",
        "unsigned amendment critical surveillance contract fiscal",
        "critical combined ALPR constitutional fourth amendment gap",
        "multi-jurisdictional surveillance deployment critical fiscal gap",
        "federal oversight surveillance technology grant critical",
        "systematic non-compliance surveillance pattern critical",
        "critical recurring unsigned instrument fiscal jurisdiction pattern",
        "ALPR procurement critical dollar threshold governance gap",
        "body camera fiscal compliance critical findings pattern",
        "surveillance vendor substitution critical governance gap",
        "CPRA refusal outside counsel high severity critical",
        "auto-renewing MSA no competitive process critical value",
        "CJIS gap continued operations critical compliance pattern",
        "surveillance policy adoption no engagement critical pattern",
        "capability preserved vendor substitution critical governance",
        "federal grant surveillance high value critical gap pattern",
        "critical unsigned instrument recurring fiscal jurisdiction",
        "combined surveillance constitutional fiscal critical pattern",
    ]
)

CATEGORY_DESCRIPTIONS = {
    "q020": "instrument_type",
    "q040": "dollar_range",
    "q060": "severity_critical",
    "q080": "gap_pattern",
    "q100": "combined",
}


# ---------------------------------------------------------------------------
# RAG prompt template
# ---------------------------------------------------------------------------

_RAG_SYSTEM = (
    "You are Oraculus, an AI audit analyst for civic accountability. "
    "Analyze the PASSAGES below and produce a cited audit finding. "
    "Each passage is labeled [doc_id:HASH]. "
    "You MUST include at least one citation in your response using the exact format: [doc_id:HASH] "
    "where HASH is copied verbatim from a passage label above. "
    "Structure: Issue statement. Supporting detail [doc_id:HASH]. Why this matters."
)

_RAG_PROMPT_TMPL = (
    "PASSAGES:\n{passages}\n\n"
    "QUERY: {query}\n\n"
    "Produce a detailed audit finding with at least one cited doc_id from PASSAGES above."
)

_REJECTED_SYSTEM = (
    "You are an audit analyst. Analyze the compliance pattern below and produce a finding. "
    "Describe the pattern and why it matters."
)

_REJECTED_PROMPT_TMPL = (
    "Investigate the following compliance pattern in the ODIA corpus:\n\n{query}"
)


# ---------------------------------------------------------------------------
# Retriever loader
# ---------------------------------------------------------------------------


def _load_retriever() -> Any:
    from oraculus_di_auditor.retrieval.hybrid import HybridRetriever

    if not _INDEX_DIR.exists():
        raise FileNotFoundError(
            f"HybridRetriever index not found at {_INDEX_DIR}. "
            "Run scripts/build_rag_index.py first."
        )
    r = HybridRetriever(model_dir=_MODEL_DIR, use_reranker=False)
    r.load(_INDEX_DIR)
    return r


def _format_passages(passages: list[dict]) -> str:
    lines = []
    for p in passages[:_TOP_K]:
        doc_id = p.get("document_id", "")
        text = p.get("text", "") or " ".join(
            str(f.get("issue", "")) for f in p.get("findings", []) if f.get("issue")
        )
        snippet = text[:_MAX_PASSAGE_CHARS].replace("\n", " ")
        if doc_id and snippet.strip():
            lines.append(f"[doc_id:{doc_id}] {snippet}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Chosen generator (Anthropic API)
# ---------------------------------------------------------------------------


def _generate_chosen(query: str, passages_text: str) -> str | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        logger.warning("ANTHROPIC_API_KEY not set -- skipping chosen generation")
        return None
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        prompt = _RAG_PROMPT_TMPL.format(passages=passages_text, query=query)
        msg = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=768,
            system=_RAG_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        result = None
        for block in msg.content:
            t = getattr(block, "text", None)
            if t:
                result = t.strip()
                break
        if not result:
            return None
        logger.info("OPUS RESPONSE (first 300 chars): %s", result[:300])
        return result
    except Exception:
        logger.exception("Anthropic chosen generation failed for query: %s", query[:60])
        return None


# ---------------------------------------------------------------------------
# Rejected generator (Ollama odia-v3)
# ---------------------------------------------------------------------------


def _generate_rejected(query: str) -> str | None:
    try:
        import httpx

        payload = {
            "model": _OLLAMA_MODEL,
            "system": _REJECTED_SYSTEM,
            "prompt": _REJECTED_PROMPT_TMPL.format(query=query),
            "stream": False,
            "options": {"num_predict": 256, "temperature": 0.7},
        }
        resp = httpx.post(
            f"{_OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=60.0,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception:
        logger.exception("Ollama rejected generation failed for query: %s", query[:60])
        return None


# ---------------------------------------------------------------------------
# Pair validation
# ---------------------------------------------------------------------------


def _has_citation(text: str) -> bool:
    import re

    # Accept doc_id: prefix, (doc_id variants, or any SHA-256 hash fragment from passages
    return (
        "doc_id:" in text
        or "(doc_id" in text
        or "[doc_id" in text
        or bool(re.search(r"\b[0-9a-f]{16,}\b", text))
    )


def _pair_is_valid(chosen: str, rejected: str) -> bool:
    if not chosen or not rejected:
        return False
    if len(chosen) < 80 or len(rejected) < 80:
        return False
    if not _has_citation(chosen):
        return False
    return True


# ---------------------------------------------------------------------------
# Main generation loop
# ---------------------------------------------------------------------------


def generate_pairs(
    retriever: Any,
    category: str,
    count: int,
    dry_run: bool = False,
) -> list[dict[str, str]]:
    templates = QUERY_TEMPLATES[category]
    pairs: list[dict[str, str]] = []
    generated = 0
    attempts = 0

    for query in templates:
        if generated >= count:
            break
        attempts += 1
        logger.info(
            "[%s] query %d/%d: %s", category, attempts, len(templates), query[:60]
        )

        passages = retriever.query(query, top_k=_TOP_K) if not dry_run else []
        passages_text = (
            _format_passages(passages) if passages else "(dry-run: no passages)"
        )

        if dry_run:
            pair = {
                "prompt": _REJECTED_PROMPT_TMPL.format(query=query),
                "chosen": f"[DRY RUN] cited response for: {query}",
                "rejected": f"[DRY RUN] uncited response for: {query}",
                "metadata": json.dumps(
                    {
                        "category": category,
                        "query": query,
                        "passages_count": 0,
                        "dry_run": True,
                    }
                ),
            }
            pairs.append(pair)
            generated += 1
            continue

        chosen = _generate_chosen(query, passages_text)
        if not chosen or not _has_citation(chosen):
            logger.warning("chosen missing citation -- skipping: %s", query[:50])
            continue

        rejected = _generate_rejected(query)
        if not rejected:
            logger.warning("rejected generation failed -- skipping: %s", query[:50])
            continue

        if not _pair_is_valid(chosen, rejected):
            logger.warning("pair failed validation -- skipping: %s", query[:50])
            continue

        pair = {
            "prompt": _REJECTED_PROMPT_TMPL.format(query=query),
            "chosen": chosen,
            "rejected": rejected,
            "metadata": json.dumps(
                {
                    "category": category,
                    "query": query,
                    "passages_count": len(passages),
                    "retriever": "hybrid",
                }
            ),
        }
        pairs.append(pair)
        generated += 1
        logger.info("[%s] pair %d/%d collected", category, generated, count)
        time.sleep(0.5)

    return pairs


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--category",
        choices=list(QUERY_TEMPLATES.keys()),
        help="Single category to generate (default: all)",
    )
    p.add_argument(
        "--all",
        action="store_true",
        help="Generate pairs for all 5 categories",
    )
    p.add_argument(
        "--count",
        type=int,
        default=14,
        help="Pairs per category (default 14; 5 categories x 14 = 70 pairs total)",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=_DEFAULT_OUTPUT,
        help="Output JSONL file (default: data/preferences_v4.jsonl)",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without hitting Anthropic API or Ollama; write placeholder pairs",
    )
    p.add_argument(
        "--append",
        action="store_true",
        help="Append to existing output file instead of overwriting",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()

    if not args.category and not args.all:
        logger.error("Specify --category <cat> or --all")
        sys.exit(1)

    categories = list(QUERY_TEMPLATES.keys()) if args.all else [args.category]

    logger.info("Loading HybridRetriever from %s", _INDEX_DIR)
    if not args.dry_run:
        retriever = _load_retriever()
        logger.info("HybridRetriever loaded")
    else:
        retriever = None
        logger.info("Dry run -- retriever not loaded")

    all_pairs: list[dict[str, str]] = []
    for cat in categories:
        logger.info(
            "Generating %d pairs for %s (%s)",
            args.count,
            cat,
            CATEGORY_DESCRIPTIONS[cat],
        )
        pairs = generate_pairs(retriever, cat, args.count, dry_run=args.dry_run)
        logger.info("[%s] collected %d/%d pairs", cat, len(pairs), args.count)
        all_pairs.extend(pairs)

    output_path: Path = args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if args.append else "w"
    written = 0
    with open(output_path, mode, encoding="utf-8") as fh:
        for pair in all_pairs:
            pair_out = {k: v for k, v in pair.items() if k != "metadata"}
            fh.write(json.dumps(pair_out, ensure_ascii=False) + "\n")
            written += 1

    logger.info("Done. %d pairs written to %s (mode=%s)", written, output_path, mode)

    per_category: dict[str, int] = {}
    for pair in all_pairs:
        meta = json.loads(pair.get("metadata", "{}"))
        cat = meta.get("category", "unknown")
        per_category[cat] = per_category.get(cat, 0) + 1
    for cat, n in sorted(per_category.items()):
        logger.info("  %s (%s): %d pairs", cat, CATEGORY_DESCRIPTIONS.get(cat, "?"), n)


if __name__ == "__main__":
    main()
