"""
Document Intelligence RAG Platform — Query API Routes
POST /query/, GET /query/history, POST /query/{id}/feedback
"""
import uuid
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, QueryLog
from app.rag.engine import rag_engine, RAGResult, Citation

logger = structlog.get_logger()
router = APIRouter(prefix="/query", tags=["Query"])


# ─── Schemas ─────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    module: Optional[str] = "general"

    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the key technical requirements in this RFP?",
                "module": "bid",
            }
        }


class CitationSchema(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int]
    section_title: Optional[str]
    excerpt: str
    relevance_score: float


class QueryResponse(BaseModel):
    id: str
    question: str
    answer: str
    citations: List[CitationSchema]
    module: str
    retrieval_time_ms: int
    llm_time_ms: int
    total_time_ms: int
    tokens_used: int
    chunks_retrieved: int
    created_at: datetime


class QueryHistoryResponse(BaseModel):
    queries: List[QueryResponse]
    total: int


class FeedbackRequest(BaseModel):
    feedback: int  # 1 = helpful, -1 = not helpful


# ─── Routes ──────────────────────────────────────────────────────────────────

@router.post("/", response_model=QueryResponse, status_code=status.HTTP_200_OK)
async def submit_query(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submit a natural language question to the RAG engine.
    Returns a cited answer grounded in the user's uploaded documents.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    if len(request.question) > 2000:
        raise HTTPException(status_code=400, detail="Question too long (max 2000 characters)")

    # Run the RAG pipeline
    result: RAGResult = await rag_engine.query(
        question=request.question,
        owner_id=current_user.id,
        db=db,
        module=request.module or "general",
    )

    # Persist the query log (audit trail)
    log_entry = QueryLog(
        id=uuid.uuid4(),
        user_id=current_user.id,
        question=request.question,
        answer=result.answer,
        citations=[
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "document_name": c.document_name,
                "page_number": c.page_number,
                "section_title": c.section_title,
                "excerpt": c.excerpt,
                "relevance_score": c.relevance_score,
            }
            for c in result.citations
        ],
        module=result.module,
        retrieval_time_ms=result.retrieval_time_ms,
        llm_time_ms=result.llm_time_ms,
        total_time_ms=result.total_time_ms,
        tokens_used=result.tokens_used,
        chunks_retrieved=result.chunks_retrieved,
    )
    db.add(log_entry)
    await db.commit()
    await db.refresh(log_entry)

    logger.info(
        "query_logged",
        query_id=str(log_entry.id),
        user_id=str(current_user.id),
        module=request.module,
    )

    return _log_to_response(log_entry, result)


@router.get("/history", response_model=QueryHistoryResponse)
async def get_query_history(
    limit: int = 20,
    offset: int = 0,
    module: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve the current user's query history."""
    query = (
        select(QueryLog)
        .where(QueryLog.user_id == current_user.id)
        .order_by(QueryLog.created_at.desc())
        .limit(min(limit, 100))
        .offset(offset)
    )

    if module:
        query = query.where(QueryLog.module == module)

    result = await db.execute(query)
    logs = result.scalars().all()

    return QueryHistoryResponse(
        queries=[_log_to_response(log) for log in logs],
        total=len(logs),
    )


@router.post("/{query_id}/feedback", status_code=status.HTTP_200_OK)
async def submit_feedback(
    query_id: str,
    request: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit thumbs up/down feedback on an answer."""
    if request.feedback not in (1, -1):
        raise HTTPException(status_code=400, detail="Feedback must be 1 (helpful) or -1 (not helpful)")

    try:
        log_uuid = uuid.UUID(query_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid query ID")

    result = await db.execute(
        select(QueryLog).where(
            QueryLog.id == log_uuid,
            QueryLog.user_id == current_user.id,
        )
    )
    log = result.scalar_one_or_none()
    if not log:
        raise HTTPException(status_code=404, detail="Query not found")

    log.feedback = request.feedback
    await db.commit()

    return {"status": "ok", "feedback_recorded": request.feedback}


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _log_to_response(log: QueryLog, result: Optional[RAGResult] = None) -> QueryResponse:
    citations = []
    raw_citations = result.citations if result else (log.citations or [])

    for c in raw_citations:
        if isinstance(c, Citation):
            citations.append(CitationSchema(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                document_name=c.document_name,
                page_number=c.page_number,
                section_title=c.section_title,
                excerpt=c.excerpt,
                relevance_score=c.relevance_score,
            ))
        elif isinstance(c, dict):
            citations.append(CitationSchema(**c))

    return QueryResponse(
        id=str(log.id),
        question=log.question,
        answer=log.answer or "",
        citations=citations,
        module=log.module,
        retrieval_time_ms=log.retrieval_time_ms or 0,
        llm_time_ms=log.llm_time_ms or 0,
        total_time_ms=log.total_time_ms or 0,
        tokens_used=log.tokens_used or 0,
        chunks_retrieved=log.chunks_retrieved or 0,
        created_at=log.created_at,
    )
