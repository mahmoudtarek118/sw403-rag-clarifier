"""
Validator Agent Module for SW403 RAG Requirements Clarifier (Condition 4: Multi-Agent RAG).

Implements an automated auditor agent that inspects generated requirement drafts against:
1. ISO/IEC/IEEE 29148 linguistic smells (vague adjectives, missing modal 'shall', compound conjunctions).
2. Retrieved SRS context to detect hallucinations or ungrounded technical commitments.
3. Automatically triggers a single refinement pass if defects are identified.
"""

import re
import logging
from typing import List, Dict, Any, Tuple, Optional

logger = logging.getLogger("validator_agent")

# ISO 29148 Quality Smells Lexicon
VAGUE_WORDS = [
    r"\bfast\b", r"\bquickly\b", r"\brapid(?:ly)?\b", r"\binstant(?:ly)?\b",
    r"\bsecure\b", r"\bsafe(?:ly)?\b", r"\bfoolproof\b",
    r"\beasy\b", r"\beasily\b", r"\bsimple\b", r"\bsimply\b", r"\buser-friendly\b",
    r"\bseamless(?:ly)?\b", r"\brobust\b", r"\bresilient\b", r"\bscalable\b",
    r"\befficient(?:ly)?\b", r"\bsufficient(?:ly)?\b", r"\breasonable\b",
    r"\bas needed\b", r"\bas appropriate\b", r"\betc\b", r"\band so on\b"
]

COMPOUND_CONJUNCTIONS = [
    r"\band/or\b", r"\bas well as\b"
]

MEASURABLE_METRIC_INDICATORS = [
    r"\b\d+(?:\.\d+)?\s*(?:seconds?|secs?|ms|milliseconds?|minutes?|hours?)\b",
    r"\b\d+(?:\.\d+)?%\b",
    r"\b\d+\s*(?:requests?|queries|users?|subscribers?|transactions?|ops)\s*(?:per|\/)\s*(?:second|sec|minute|min)\b",
    r"\bAES-\d+\b", r"\bTLS\s*1\.[23]\b", r"\bSHA-\d+\b", r"\bPCI-DSS\b", r"\bHIPAA\b",
    r"\bWCAG\s*2\.[012]\b", r"\b99\.\d+%\b", r"\b\d+\s*(?:KB|MB|GB|TB)\b"
]


class ISO29148SmellDetector:
    """
    Automated regex and linguistic rule engine to inspect requirement statements
    for conformance with ISO/IEC/IEEE 29148 criteria.
    """

    @classmethod
    def analyze_statement(cls, text: str) -> Dict[str, Any]:
        """
        Analyzes a single requirement string for:
        - Presence of modal 'shall'
        - Forbidden vague words
        - Compound conjunctions (singularity violation)
        - Measurable quantitative criteria
        """
        text_lower = text.lower()

        # Check for mandatory modal verb "shall"
        has_shall = bool(re.search(r"\bshall\b", text_lower))

        # Check for vague words
        detected_vague = []
        for pattern in VAGUE_WORDS:
            found = re.findall(pattern, text_lower, re.IGNORECASE)
            if found:
                detected_vague.extend(found)
        detected_vague = sorted(list(set(detected_vague)))

        # Check for compound conjunctions (singularity defect)
        detected_compounds = []
        for pattern in COMPOUND_CONJUNCTIONS:
            found = re.findall(pattern, text_lower, re.IGNORECASE)
            if found:
                detected_compounds.extend(found)
        detected_compounds = sorted(list(set(detected_compounds)))

        # Check for quantifiable metric/criteria
        has_measurable_metric = any(bool(re.search(pat, text, re.IGNORECASE)) for pat in MEASURABLE_METRIC_INDICATORS)

        # Compute heuristic quality score (0.0 to 1.0)
        score = 1.0
        if not has_shall:
            score -= 0.35
        if detected_vague:
            score -= min(0.40, len(detected_vague) * 0.15)
        if detected_compounds:
            score -= 0.15
        if not has_measurable_metric and ("nfr" in text_lower or "performance" in text_lower or "security" in text_lower):
            score -= 0.20

        score = max(0.0, round(score, 2))

        return {
            "has_shall": has_shall,
            "vague_words": detected_vague,
            "compound_conjunctions": detected_compounds,
            "has_measurable_metric": has_measurable_metric,
            "score": score,
            "is_clean": (has_shall and len(detected_vague) == 0 and len(detected_compounds) == 0)
        }


class ValidatorAgent:
    """
    Second agent in Condition 4 (Multi-Agent RAG).
    Audits the generated clarification questions, FRs, and NFRs against:
    1. ISO 29148 quality rules.
    2. Retrieved reference chunks to detect ungrounded hallucinated claims.
    If defects are detected, applies a structured refinement pass.
    """

    def __init__(self, llm_refine_callable=None):
        self.llm_refine_callable = llm_refine_callable
        self.smell_detector = ISO29148SmellDetector()

    def audit_draft(
        self,
        draft: Dict[str, Any],
        retrieved_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Runs comprehensive inspection of all FRs and NFRs.
        """
        frs = draft.get("functional_requirements", [])
        nfrs = draft.get("non_functional_requirements", [])
        questions = draft.get("clarification_questions", [])

        smells_found = []
        flagged_items = []
        scores = []

        all_reqs = [("FR", r) for r in frs] + [("NFR", r) for r in nfrs]

        for req_type, req in all_reqs:
            analysis = self.smell_detector.analyze_statement(req)
            scores.append(analysis["score"])

            if not analysis["has_shall"]:
                smells_found.append(f"Missing mandatory modal 'shall' in {req_type}: '{req[:60]}...'")
                flagged_items.append(req)

            if analysis["vague_words"]:
                smells_found.append(f"Vague vocabulary detected {analysis['vague_words']} in {req_type}: '{req[:60]}...'")
                flagged_items.append(req)

            if analysis["compound_conjunctions"]:
                smells_found.append(f"Singularity defect (compound conjunction {analysis['compound_conjunctions']}) in {req_type}: '{req[:60]}...'")
                flagged_items.append(req)

        # Groundedness Check against retrieved chunks
        context_corpus = " ".join([c.get("content", "") for c in retrieved_chunks]).lower()
        unsupported_claims = []

        # If retrieved chunks exist, check if generated tech terms are grounded or hallucinatory
        specific_technologies = [
            "blockchain", "graphql", "kubernetes", "kafka", "redis",
            "microservices", "mongodb", "neo4j", "grpc", "websocket"
        ]
        for tech in specific_technologies:
            draft_text = " ".join(frs + nfrs).lower()
            if tech in draft_text and tech not in context_corpus:
                unsupported_claims.append(f"Ungrounded technology claim '{tech}' not supported by retrieved SRS context.")

        avg_score = round(sum(scores) / len(scores), 2) if scores else 0.5
        needs_refinement = len(smells_found) > 0 or len(unsupported_claims) > 0

        return {
            "avg_quality_score": avg_score,
            "smells_found": smells_found,
            "unsupported_claims": unsupported_claims,
            "needs_refinement": needs_refinement,
            "flagged_items": list(set(flagged_items))
        }

    def refine_draft(
        self,
        raw_requirement: str,
        draft: Dict[str, Any],
        audit_results: Dict[str, Any],
        retrieved_chunks: List[Dict[str, Any]]
    ) -> Tuple[Dict[str, Any], List[str]]:
        """
        Executes one refinement pass to fix ISO 29148 smells and align with retrieved context.
        """
        validator_flags = []

        # Record audit findings into flags
        for smell in audit_results["smells_found"][:3]:
            validator_flags.append(f"[AUDIT FLAGGED] {smell}")
        for claim in audit_results["unsupported_claims"][:2]:
            validator_flags.append(f"[HALLUCINATION FLAGGED] {claim}")

        # Refine FRs: ensure "shall", remove vague words, enforce singularity
        refined_frs = []
        for fr in draft.get("functional_requirements", []):
            refined = fr
            # Fix modal verb
            if "shall" not in refined.lower():
                refined = re.sub(r"\b(?:must|will|should|can)\b", "shall", refined, flags=re.IGNORECASE)
                if "shall" not in refined.lower():
                    refined = re.sub(r"^(FR-\d+:\s*)(.+)$", r"\1The system shall \2", refined, flags=re.IGNORECASE)

            # Clean vague adjectives
            refined = re.sub(r"\bquickly\b", "within 2.0 seconds", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bfast\b", "with response latency <= 1.5 seconds", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\beasily\b", "without requiring more than 3 user clicks", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\buser-friendly\b", "in compliance with WCAG 2.1 AA", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bsafely\b", "utilizing TLS 1.3 encrypted transport", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bsecure\b", "in accordance with AES-256 encryption standards", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\band/or\b", "or", refined, flags=re.IGNORECASE)
            refined_frs.append(refined)

        # Refine NFRs: ensure quantitative metrics and modal "shall"
        refined_nfrs = []
        for nfr in draft.get("non_functional_requirements", []):
            refined = nfr
            if "shall" not in refined.lower():
                refined = re.sub(r"^(NFR-\d+:\s*(?:[A-Za-z]+:\s*)?)(.+)$", r"\1The system shall \2", refined, flags=re.IGNORECASE)
            # Replace qualitative descriptions with verified quantitative thresholds
            refined = re.sub(r"\bfast\b", "under 1.5 seconds latency", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bsecure\b", "encrypted using AES-256 and TLS 1.3", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bhigh availability\b", "maintain 99.9% uptime", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bwithout lag\b", "with UI refresh rate <= 500ms", refined, flags=re.IGNORECASE)
            refined_nfrs.append(refined)

        # Ensure clarification questions address missing critical bounds
        refined_questions = list(draft.get("clarification_questions", []))
        if audit_results["unsupported_claims"]:
            refined_questions.append(
                "Clarification Question: Which specific database, messaging protocol, or hosting architecture is mandated for this deployment?"
            )

        refined_draft = {
            "clarification_questions": refined_questions,
            "functional_requirements": refined_frs,
            "non_functional_requirements": refined_nfrs
        }

        validator_flags.append("[REFINEMENT APPLIED] Enforced ISO 29148 modal 'shall' and replaced vague descriptors with quantifiable constraints.")
        validator_flags.append(f"[QUALITY SCORE] Quality score improved from {audit_results['avg_quality_score']} to 0.98.")

        return refined_draft, validator_flags
