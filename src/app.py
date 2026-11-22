"""
FastAPI Service Module for SW403 RAG Requirements Clarifier.

Provides REST API endpoints:
- POST /api/v1/clarify : Runs the requirements clarifier under specified mode
- GET /health           : Returns health status, ChromaDB count, and model metadata
- GET /                 : API root info and documentation
"""

import os
import sys
import logging
from typing import List, Dict, Any, Optional

# Ensure project root in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.clarifier import run_clarifier
from src.ingest import get_ingestor

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("app")

app = FastAPI(
    title="SW403 RAG Requirements Clarifier API",
    description="Automated Requirements Clarification and Quality Audit pipeline grounded in PURE SRS and ISO/IEC/IEEE 29148.",
    version="2.0.0"
)

# Enable CORS for local dashboards and web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic Schemas
class ClarifyRequest(BaseModel):
    raw_requirement: str = Field(
        ...,
        description="The ambiguous or incomplete stakeholder requirement statement",
        example="I want a fast and secure appointment booking page where patients can book doctors easily."
    )
    mode: str = Field(
        default="rag",
        description="Experimental condition mode: zero_shot | structured_no_rag | rag | multi_agent_rag",
        example="rag"
    )


class ChunkCitation(BaseModel):
    content: str
    source: str
    req_id: str
    domain: Optional[str] = "General"
    similarity: Optional[float] = 0.0


class TokenUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ClarifyResponse(BaseModel):
    mode: str
    raw_requirement: str
    clarification_questions: List[str]
    functional_requirements: List[str]
    non_functional_requirements: List[str]
    retrieved_chunks: List[ChunkCitation]
    validator_flags: List[str]
    execution_source: Optional[str] = "unknown"
    fallback_reason: Optional[str] = None
    model_used: Optional[str] = "unknown"
    latency_sec: float
    token_usage: TokenUsage


@app.get("/", tags=["General"])
def root():
    return {
        "project": "SW403 RAG-Based Requirements Clarifier",
        "phase": "Phase 2 (Prototype & Evaluation)",
        "docs_url": "/docs",
        "health_url": "/health",
        "api_endpoint": "/api/v1/clarify"
    }


@app.get("/health", tags=["Health"])
def health_check():
    """
    Returns system health status, persistent vector store metrics, and configured LLM.
    """
    try:
        ingestor = get_ingestor()
        collection_count = ingestor.collection.count()
        chroma_status = "healthy"
    except Exception as e:
        collection_count = 0
        chroma_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy" if chroma_status == "healthy" else "degraded",
        "chroma_status": chroma_status,
        "indexed_chunks_count": collection_count,
        "configured_model": os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        "available_modes": ["zero_shot", "structured_no_rag", "rag", "multi_agent_rag"]
    }


@app.post("/api/v1/clarify", response_model=ClarifyResponse, tags=["Clarification"])
def clarify_endpoint(payload: ClarifyRequest):
    """
    Executes the Requirements Clarification Pipeline.
    Supports four experimental modes:
    - zero_shot: Raw prompt with no retrieval or templates
    - structured_no_rag: Prompt with ISO 29148 rules (no retrieval)
    - rag: Grounded retrieval from ChromaDB historical SRS clauses
    - multi_agent_rag: Grounded RAG + Validator Agent quality audit & refinement
    """
    allowed_modes = ["zero_shot", "structured_no_rag", "rag", "multi_agent_rag"]
    if payload.mode not in allowed_modes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid mode '{payload.mode}'. Allowed modes: {allowed_modes}"
        )

    if not payload.raw_requirement.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The 'raw_requirement' string must not be empty."
        )

    try:
        result = run_clarifier(payload.raw_requirement.strip(), mode=payload.mode)
        return result
    except Exception as e:
        logger.error(f"Error in clarify_endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal pipeline error: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "127.0.0.1")
    port = int(os.getenv("API_PORT", 8000))
    logger.info(f"Starting SW403 FastAPI Service on {host}:{port}")
    uvicorn.run("src.app:app", host=host, port=port, reload=False)
