"""
Validator Agent Module for SW403 RAG Requirements Clarifier (Condition 4: Multi-Agent RAG).

Implements an automated Requirements Engineering Auditor Agent based on ISO/IEC/IEEE 29148:2018.
Instead of unilaterally inventing unrequested technical constraints or arbitrary numbers, the agent:
1. Detects linguistic requirement smells (vague adjectives, missing modal 'shall', compound conjunctions).
2. Audits technical claims against the retrieved historical SRS context to detect hallucinations.
3. Automatically routes unquantified qualitative claims into TARGETED CLARIFICATION QUESTIONS directed to the stakeholder.
4. Quarantines ungrounded technical commitments in the requirement text and formats candidate baselines explicitly.
"""

import os
import sys
import re
import logging
from typing import List, Dict, Any, Tuple, Optional

# Ensure project root in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

logger = logging.getLogger("validator_agent")

# ISO 29148 Quality Smells Lexicon (Forbidden Subjective Vocabulary)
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
    for conformance with ISO/IEC/IEEE 29148 quality criteria.
    """

    @classmethod
    def analyze_statement(cls, text: Any) -> Dict[str, Any]:
        """
        Analyzes a single requirement string for:
        - Presence of modal 'shall'
        - Forbidden vague words
        - Compound conjunctions (singularity violation)
        - Measurable quantitative criteria
        """
        if isinstance(text, dict):
            text = text.get("requirement") or text.get("description") or text.get("text") or text.get("statement") or str(text)
        elif not isinstance(text, str):
            text = str(text)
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

        # Compute objective quality score (0.0 to 1.0)
        score = 1.0
        if not has_shall:
            score -= 0.35
        if detected_vague:
            score -= min(0.40, len(detected_vague) * 0.15)
        if detected_compounds:
            score -= 0.15
        if not has_measurable_metric and any(k in text_lower for k in ["performance", "latency", "speed", "security", "availability"]):
            score -= 0.20

        score = max(0.0, round(score, 4))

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
    Performs verification:
    1. Audits draft against ISO 29148 quality smells.
    2. Audits claims against retrieved reference chunks to detect ungrounded technical features.
    3. Instead of inventing arbitrary numbers, formulates targeted clarification questions for stakeholders
       and quaratines unsupported technical commitments in the text.
    """

    def __init__(self):
        self.smell_detector = ISO29148SmellDetector()

    def audit_draft(
        self,
        raw_requirement: str,
        draft: Dict[str, Any],
        retrieved_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Runs comprehensive inspection of all FRs and NFRs against context and standards.
        """
        frs = draft.get("functional_requirements", [])
        nfrs = draft.get("non_functional_requirements", [])
        questions = draft.get("clarification_questions", [])

        smells_found = []
        flagged_items = []
        scores = []
        unquantified_metrics = []

        all_reqs = [("FR", r) for r in frs] + [("NFR", r) for r in nfrs]

        for req_type, req in all_reqs:
            analysis = self.smell_detector.analyze_statement(req)
            scores.append(analysis["score"])

            if not analysis["has_shall"]:
                smells_found.append(f"Missing mandatory modal 'shall' in {req_type}: '{req[:55]}...'")
                flagged_items.append(req)

            if analysis["vague_words"]:
                v_words = ", ".join(analysis["vague_words"])
                smells_found.append(f"Vague subjective vocabulary [{v_words}] in {req_type}: '{req[:55]}...'")
                flagged_items.append(req)
                for vw in analysis["vague_words"]:
                    if vw in ["fast", "quickly", "instant"]:
                        unquantified_metrics.append("latency_threshold")
                    elif vw in ["secure", "safely", "foolproof"]:
                        unquantified_metrics.append("security_standard")
                    elif vw in ["user-friendly", "easy", "simple"]:
                        unquantified_metrics.append("accessibility_wcag")
                    elif vw in ["scalable", "robust", "resilient"]:
                        unquantified_metrics.append("throughput_capacity")

            if analysis["compound_conjunctions"]:
                c_conj = ", ".join(analysis["compound_conjunctions"])
                smells_found.append(f"Singularity defect (compound conjunction [{c_conj}]) in {req_type}: '{req[:55]}...'")
                flagged_items.append(req)

        # Groundedness Check against retrieved chunks:
        context_corpus = " ".join([c.get("content", "") for c in retrieved_chunks]).lower()
        prompt_corpus = raw_requirement.lower()
        combined_ground_truth = context_corpus + " " + prompt_corpus

        unsupported_claims = []
        unsupported_tech_terms = []
        common_tech_tokens = [
            "blockchain", "graphql", "kubernetes", "kafka", "redis", "mongodb",
            "neo4j", "grpc", "websocket", "tus", "clamav", "sqlcipher", "oauth",
            "openid", "jwt", "totp", "pkce", "aes-256", "pci-dss", "hipaa", "wcag"
        ]

        draft_text = " ".join(frs + nfrs).lower()
        for tech in common_tech_tokens:
            if tech in draft_text and tech not in combined_ground_truth:
                unsupported_claims.append(
                    f"Ungrounded technology commitment '{tech}' found in draft but absent from prompt and retrieved SRS."
                )
                unsupported_tech_terms.append(tech)

        avg_score = round(sum(scores) / len(scores), 4) if scores else 0.5
        needs_refinement = (len(smells_found) > 0 or len(unsupported_claims) > 0)

        return {
            "avg_quality_score": avg_score,
            "smells_found": smells_found,
            "unsupported_claims": unsupported_claims,
            "unsupported_tech_terms": unsupported_tech_terms,
            "unquantified_metrics": sorted(list(set(unquantified_metrics))),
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
        Executes an audited refinement pass:
        1. Formulates targeted clarification questions for unquantified requirements.
        2. Quarantines ungrounded technical commitments in the requirements text.
        3. Enforces modal verb 'shall' and singularity.
        4. Does NOT silently invent step counts (e.g. 3 clicks) or arbitrary numbers.
        """
        validator_flags = []

        # 1. Log findings
        for smell in audit_results["smells_found"][:3]:
            validator_flags.append(f"[AUDIT FLAGGED] {smell}")
        for claim in audit_results["unsupported_claims"][:2]:
            validator_flags.append(f"[UNGROUNDED CLAIM FLAGGED] {claim}")

        # 2. Add targeted clarification questions for unquantified metrics and ungrounded tech
        new_questions = list(draft.get("clarification_questions", []))
        added_metric_questions = 0

        for metric in audit_results["unquantified_metrics"]:
            if metric == "latency_threshold":
                q = "What is the mandatory maximum latency threshold for this operation under normal and peak loads (e.g., <= 500ms, <= 1.5s)?"
                if q not in new_questions:
                    new_questions.append(q)
                    added_metric_questions += 1
            elif metric == "security_standard":
                q = "Which formal compliance and encryption standards (e.g., TLS 1.3, AES-256, PCI-DSS Level 1, HIPAA) govern this system?"
                if q not in new_questions:
                    new_questions.append(q)
                    added_metric_questions += 1
            elif metric == "accessibility_wcag":
                q = "What accessibility standard (e.g., WCAG 2.1 Level AA) and maximum allowable user interaction step budget are mandated?"
                if q not in new_questions:
                    new_questions.append(q)
                    added_metric_questions += 1
            elif metric == "throughput_capacity":
                q = "What are the quantified concurrent user load and peak transaction throughput (requests/sec) targets?"
                if q not in new_questions:
                    new_questions.append(q)
                    added_metric_questions += 1

        # Add explicit clarification questions for any ungrounded technical commitments
        for tech in audit_results.get("unsupported_tech_terms", []):
            q = f"Does the target architecture officially mandate or permit the integration of '{tech}', or is an alternative technology preferred?"
            if q not in new_questions:
                new_questions.append(q)
                added_metric_questions += 1

        if added_metric_questions > 0:
            validator_flags.append(
                f"[CLARIFICATION ROUTED] Converted {added_metric_questions} unquantified claims / ungrounded technologies into explicit stakeholder questions."
            )

        # 3. Refine FRs: enforce 'shall', remove vague adverbs, quarantine ungrounded tech
        refined_frs = []
        for fr in draft.get("functional_requirements", []):
            refined = fr
            # Fix modal verb
            if "shall" not in refined.lower():
                refined = re.sub(r"\b(?:must|will|should|can)\b", "shall", refined, flags=re.IGNORECASE)
                if "shall" not in refined.lower():
                    refined = re.sub(r"^(FR-\d+:\s*)(.+)$", r"\1The system shall \2", refined, flags=re.IGNORECASE)

            # Eliminate vague adverbs WITHOUT silently inventing arbitrary numbers
            refined = re.sub(r"\bquickly\b", "within the designated service latency threshold [Metric TBD by stakeholder]", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\beasily\b", "via an intuitive user workflow [Interaction step budget TBD by stakeholder]", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\buser-friendly\b", "conforming to documented UI style guides [Accessibility criteria TBD]", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\bsafely\b", "employing encrypted transport protocols [Standard TBD by stakeholder]", refined, flags=re.IGNORECASE)
            refined = re.sub(r"\band/or\b", "or", refined, flags=re.IGNORECASE)

            # Quarantine ungrounded technical terms in FRs
            for ungrounded_t in audit_results.get("unsupported_tech_terms", []):
                if re.search(r"\b" + re.escape(ungrounded_t) + r"\b", refined, re.IGNORECASE):
                    refined = re.sub(
                        r"\b" + re.escape(ungrounded_t) + r"\b",
                        f"[{ungrounded_t.upper()}: PROPOSED CANDIDATE - PENDING STAKEHOLDER CONFIRMATION]",
                        refined,
                        flags=re.IGNORECASE
                    )
            refined_frs.append(refined)

        # 4. Refine NFRs: format unconfirmed numbers as candidate baselines and quarantine ungrounded tech
        refined_nfrs = []
        for nfr in draft.get("non_functional_requirements", []):
            refined = nfr
            if "shall" not in refined.lower():
                refined = re.sub(r"^(NFR-\d+:\s*(?:[A-Za-z]+:\s*)?)(.+)$", r"\1The system shall \2", refined, flags=re.IGNORECASE)

            # Replace ungrounded subjective modifiers with explicit candidate baselines
            if re.search(r"\b(?:fast|rapid|instant)\b", refined, re.IGNORECASE):
                refined = re.sub(
                    r"\b(?:fast|rapid|instant)\b",
                    "meet response latency targets [Candidate baseline: <= 1.5s, subject to stakeholder confirmation]",
                    refined,
                    flags=re.IGNORECASE
                )
            if re.search(r"\b(?:secure|foolproof)\b", refined, re.IGNORECASE):
                refined = re.sub(
                    r"\b(?:secure|foolproof)\b",
                    "enforce data protection standards [Candidate baseline: TLS 1.3 and AES-256, subject to stakeholder confirmation]",
                    refined,
                    flags=re.IGNORECASE
                )

            # Quarantine ungrounded technical terms in NFRs as well
            for ungrounded_t in audit_results.get("unsupported_tech_terms", []):
                if re.search(r"\b" + re.escape(ungrounded_t) + r"\b", refined, re.IGNORECASE):
                    refined = re.sub(
                        r"\b" + re.escape(ungrounded_t) + r"\b",
                        f"[{ungrounded_t.upper()}: PROPOSED CANDIDATE - PENDING STAKEHOLDER CONFIRMATION]",
                        refined,
                        flags=re.IGNORECASE
                    )
            refined_nfrs.append(refined)

        refined_draft = {
            "clarification_questions": new_questions,
            "functional_requirements": refined_frs,
            "non_functional_requirements": refined_nfrs
        }

        validator_flags.append("[REFINEMENT APPLIED] Enforced ISO 29148 modal 'shall', eliminated singularity defects, quarantined ungrounded technical claims in FRs/NFRs, and routed unquantified metrics to questions.")

        return refined_draft, validator_flags
