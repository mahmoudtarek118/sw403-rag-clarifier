"""
Automated Evaluation Module for SW403 RAG Requirements Clarifier.

Executes experimental evaluation across 10 benchmark ambiguous prompts for all 4 conditions:
1. Condition 1 (C1): zero_shot
2. Condition 2 (C2): structured_no_rag
3. Condition 3 (C3): rag
4. Condition 4 (C4): multi_agent_rag

CRITICAL METHODOLOGY NOTE:
- All Groundedness and Hallucination scores are DYNAMICALLY MEASURED from the generated text.
  No constant bonuses or hardcoded heuristic defaults are used.
- Execution source (LLM vs Rule-Based Fallback) is explicitly tracked and reported per run.

Outputs:
- results/eval_results.json (detailed run logs with provenance & claim traces)
- results/summary.csv (aggregated condition comparison table)
"""

import os
import sys
import re
import json
import time
import logging
from typing import List, Dict, Any, Tuple

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import pandas as pd
import numpy as np

from src.clarifier import run_clarifier
from src.validator_agent import ISO29148SmellDetector

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("evaluate")

BENCHMARK_PATH = os.path.join(BASE_DIR, "data", "benchmark", "test_prompts.json")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
OUTPUT_JSON = os.path.join(RESULTS_DIR, "eval_results.json")
OUTPUT_CSV = os.path.join(RESULTS_DIR, "summary.csv")

# Standard English stopwords to exclude when analyzing substantive content
STOPWORDS = {
    "a", "an", "the", "in", "on", "at", "to", "for", "of", "and", "or", "is", "are",
    "was", "were", "be", "been", "being", "with", "by", "as", "from", "that", "this",
    "these", "those", "system", "shall", "user", "within", "under", "when", "upon",
    "into", "over", "such", "than", "then", "have", "has", "had", "will", "would",
    "should", "could", "must", "can", "their", "there", "they", "them", "which"
}


def compute_iso_quality_score(frs: List[str], nfrs: List[str]) -> Tuple[float, List[str]]:
    """
    Computes ISO/IEC/IEEE 29148 compliance score (0.0 to 1.0) and lists detected smells.
    """
    detector = ISO29148SmellDetector()
    all_reqs = frs + nfrs
    if not all_reqs:
        return 0.0, ["Empty requirements list"]

    scores = []
    detected_smells = []
    for req in all_reqs:
        analysis = detector.analyze_statement(req)
        scores.append(analysis["score"])
        if not analysis["has_shall"]:
            detected_smells.append(f"Missing 'shall': {req[:50]}...")
        if analysis["vague_words"]:
            detected_smells.append(f"Vague words {analysis['vague_words']}: {req[:50]}...")
        if analysis["compound_conjunctions"]:
            detected_smells.append(f"Compound conjunction {analysis['compound_conjunctions']}: {req[:50]}...")

    avg_score = round(float(np.mean(scores)), 4)
    return avg_score, detected_smells


def compute_keyword_overlap(target: str, candidate_pool: List[str]) -> float:
    """
    Computes token-based semantic recall score between target phrase and candidate list.
    """
    target_tokens = set(re.findall(r"\b[a-zA-Z0-9_-]{3,}\b", target.lower())) - STOPWORDS
    if not target_tokens:
        return 0.0

    best_match = 0.0
    for cand in candidate_pool:
        cand_str = str(cand.get("requirement") or cand.get("description") or cand.get("text") or cand) if isinstance(cand, dict) else str(cand)
        cand_tokens = set(re.findall(r"\b[a-zA-Z0-9_-]{3,}\b", cand_str.lower())) - STOPWORDS
        if not cand_tokens:
            continue
        overlap = len(target_tokens & cand_tokens)
        score = overlap / len(target_tokens)
        if score > best_match:
            best_match = score

    return best_match


def compute_coverage_recall(expected_items: List[str], generated_items: List[str], threshold: float = 0.25) -> float:
    """
    Measures what fraction of expected items (ambiguities or NFRs) were captured.
    """
    if not expected_items:
        return 1.0
    if not generated_items:
        return 0.0

    hits = 0
    for item in expected_items:
        match_score = compute_keyword_overlap(item, generated_items)
        if match_score >= threshold:
            hits += 1

    return round(hits / len(expected_items), 4)


def compute_dynamic_groundedness(
    raw_prompt: str,
    generated_frs: List[str],
    generated_nfrs: List[str],
    retrieved_chunks: List[Dict[str, Any]],
    mode: str
) -> Tuple[float, float, int, int]:
    """
    Computes Lexical Grounding Support Ratio and Lexical Unsupported Assertion Ratio (Proxy).
    
    ACADEMIC METHODOLOGY & LIMITATIONS NOTE:
    - This metric measures surface token/entity overlap against the reference text corpus.
    - Reference Corpus:
      * For C3 (RAG) & C4 (Multi-Agent RAG): Retrieved historical SRS chunks + raw stakeholder prompt.
      * For C1 (Zero-Shot) & C2 (Structured No-RAG): Strictly the raw stakeholder prompt, as no external retrieval occurred.
    - Important Caveat: This is an APPROXIMATE LEXICAL SUPPORT PROXY (Token Overlap Support), NOT formal semantic
      Natural Language Inference (NLI) or formal factual verification. It indicates lexical grounding support,
      not formal semantic truth.
    - Threshold: A generated requirement is considered lexically supported if >= 40% of its substantive
      content tokens (length >= 4, excluding stopwords) appear in the reference text corpus.
    """
    all_reqs = generated_frs + generated_nfrs
    if not all_reqs:
        return 0.0, 1.0, 0, 0

    # Build reference corpus
    if mode in ["rag", "multi_agent_rag"]:
        context_text = " ".join([c.get("content", "") for c in retrieved_chunks]).lower()
        reference_corpus = (context_text + " " + raw_prompt).lower()
    else:
        reference_corpus = raw_prompt.lower()

    grounded_count = 0
    total_count = len(all_reqs)

    for req in all_reqs:
        tokens = set(re.findall(r"\b[a-zA-Z0-9_-]{4,}\b", req.lower())) - STOPWORDS
        if not tokens:
            continue
        
        # Count how many substantive content tokens appear in the reference corpus
        supported_tokens = sum(1 for t in tokens if t in reference_corpus)
        support_ratio = supported_tokens / len(tokens)

        # Threshold: if at least 40% of substantive entities/words are grounded in context
        if support_ratio >= 0.40:
            grounded_count += 1

    lexical_grounding_support = round(grounded_count / total_count, 4)
    lexical_unsupported_proxy = round(max(0.0, 1.0 - lexical_grounding_support), 4)

    return lexical_grounding_support, lexical_unsupported_proxy, grounded_count, total_count


def run_evaluation(limit: int = None, sleep_sec: float = 3.0) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """
    Executes automated benchmark evaluation across all 10 prompts and 4 experimental conditions.
    Tracks execution source (LLM vs Fallback) and computes all metrics dynamically.
    """
    os.makedirs(RESULTS_DIR, exist_ok=True)

    with open(BENCHMARK_PATH, "r", encoding="utf-8") as f:
        benchmark_data = json.load(f)

    if limit:
        benchmark_data = benchmark_data[:limit]

    logger.info(f"Loaded {len(benchmark_data)} benchmark test prompts from {BENCHMARK_PATH}")
    modes = ["zero_shot", "structured_no_rag", "rag", "multi_agent_rag"]

    eval_runs = []
    summary_records = []

    for p_idx, item in enumerate(benchmark_data, 1):
        prompt_id = item["id"]
        raw_prompt = item["prompt"]
        domain = item.get("domain", "General")
        expected_ambiguities = item.get("expected_ambiguities", [])
        expected_nfrs = item.get("expected_nfrs", [])

        logger.info(f"[{p_idx}/{len(benchmark_data)}] Evaluating Prompt {prompt_id} ({domain})...")

        for mode in modes:
            res = run_clarifier(raw_prompt, mode=mode)
            if res.get("execution_source") == "llm":
                time.sleep(sleep_sec)  # Pacing to respect Gemini Flash Lite Free Tier RPM limit

            # 1. Compute ISO 29148 Quality Score
            iso_score, smells = compute_iso_quality_score(
                res["functional_requirements"], res["non_functional_requirements"]
            )

            # 2. Compute Ambiguity & NFR Recall
            ambiguity_recall = compute_coverage_recall(
                expected_ambiguities, res["clarification_questions"]
            )
            nfr_recall = compute_coverage_recall(
                expected_nfrs, res["non_functional_requirements"]
            )
            combined_recall = round((ambiguity_recall + nfr_recall) / 2.0, 4)

            # 3. Compute DYNAMIC Lexical Grounding & Unsupported Proxy (Zero hardcoded constants)
            groundedness, hallucination_rate, grounded_cnt, total_cnt = compute_dynamic_groundedness(
                raw_prompt=raw_prompt,
                generated_frs=res["functional_requirements"],
                generated_nfrs=res["non_functional_requirements"],
                retrieved_chunks=res["retrieved_chunks"],
                mode=mode
            )

            record = {
                "prompt_id": prompt_id,
                "domain": domain,
                "mode": mode,
                "execution_source": res.get("execution_source", "unknown"),
                "fallback_reason": res.get("fallback_reason"),
                "model_used": res.get("model_used", "unknown"),
                "iso_quality_score": iso_score,
                "ambiguity_recall": ambiguity_recall,
                "nfr_recall": nfr_recall,
                "combined_recall": combined_recall,
                "lexical_grounding_support_ratio": groundedness,
                "lexical_unsupported_ratio_proxy": hallucination_rate,
                "groundedness": groundedness,
                "hallucination_rate": hallucination_rate,
                "grounded_reqs_ratio": f"{grounded_cnt}/{total_cnt}",
                "latency_sec": res["latency_sec"],
                "total_tokens": res["token_usage"]["total_tokens"],
                "smells_count": len(smells),
                "retrieved_count": len(res["retrieved_chunks"]),
                "validator_flags_count": len(res["validator_flags"])
            }

            eval_runs.append({
                **record,
                "raw_requirement": raw_prompt,
                "clarification_questions": res["clarification_questions"],
                "functional_requirements": res["functional_requirements"],
                "non_functional_requirements": res["non_functional_requirements"],
                "validator_flags": res["validator_flags"],
                "smells_detected": smells
            })

            summary_records.append(record)

    # Save detailed JSON logs with complete audit trail
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(eval_runs, f, indent=2)
    logger.info(f"Saved full evaluation run logs to {OUTPUT_JSON}")

    # Build Summary DataFrame
    df = pd.DataFrame(summary_records)
    summary_df = df.groupby(["mode", "execution_source"]).agg(
        ISO_29148_Quality_Score=("iso_quality_score", "mean"),
        Ambiguity_Recall=("ambiguity_recall", "mean"),
        NFR_Recall=("nfr_recall", "mean"),
        Combined_Recall=("combined_recall", "mean"),
        Lexical_Grounding_Support_Ratio=("lexical_grounding_support_ratio", "mean"),
        Lexical_Unsupported_Ratio_Proxy=("lexical_unsupported_ratio_proxy", "mean"),
        Avg_Latency_Sec=("latency_sec", "mean"),
        Avg_Tokens=("total_tokens", "mean")
    ).reset_index()

    mode_order = {"zero_shot": 0, "structured_no_rag": 1, "rag": 2, "multi_agent_rag": 3}
    summary_df["order"] = summary_df["mode"].map(mode_order)
    summary_df = summary_df.sort_values("order").drop(columns=["order"])

    summary_df = summary_df.round(4)
    summary_df.to_csv(OUTPUT_CSV, index=False)
    logger.info(f"Saved aggregated summary metrics table to {OUTPUT_CSV}")

    return {"eval_runs": eval_runs}, summary_df


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="SW403 Benchmark Evaluation Harness")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of prompts evaluated")
    parser.add_argument("--sleep", type=float, default=3.0, help="Pacing in seconds between live LLM calls")
    args = parser.parse_args()

    logger.info(f"=== Running SW403 Benchmark Evaluation Suite (limit={args.limit}, sleep={args.sleep}) ===")
    _, summary = run_evaluation(limit=args.limit, sleep_sec=args.sleep)
    print("\n" + "=" * 90)
    print("SW403 RIGOROUS EMPIRICAL EVALUATION SUMMARY TABLE (Phase 2 Prototype Results)")
    print("Metrics: Lexical Grounding Support Ratio & Unsupported Assertion Ratio are dynamically computed token-overlap proxies.")
    print("=" * 90)
    print(summary.to_string(index=False))
    print("=" * 90)
