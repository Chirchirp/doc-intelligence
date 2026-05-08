"""
Document Intelligence RAG Platform — RAG Engine
Phase 1: Retrieve → Augment → Generate → Cite

This is the core intelligence layer. It:
1. Retrieves semantically relevant document chunks
2. Builds a structured prompt with context
3. Calls the Groq API (ultra-fast LPU inference)
4. Returns a grounded, cited answer
"""
import time
import uuid
from typing import List, Optional, AsyncGenerator
from dataclasses import dataclass
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from groq import Groq

from app.core.config import settings
from app.ingestion.pipeline import DocumentEmbedder

logger = structlog.get_logger()

# Groq client — OpenAI-compatible interface
groq_client = Groq(api_key=settings.GROQ_API_KEY)


# ─── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class Citation:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int]
    section_title: Optional[str]
    excerpt: str
    relevance_score: float


@dataclass
class RAGResult:
    question: str
    answer: str
    citations: List[Citation]
    retrieval_time_ms: int
    llm_time_ms: int
    total_time_ms: int
    tokens_used: int
    chunks_retrieved: int
    module: str


# ─── Retriever ───────────────────────────────────────────────────────────────

class Retriever:
    """
    Performs semantic similarity search against the vector store.
    Filtered by owner_id to enforce data isolation (row-level security).
    """

    @staticmethod
    async def retrieve(
        query: str,
        owner_id: uuid.UUID,
        db: AsyncSession,
        top_k: int = settings.TOP_K_RETRIEVAL,
        module_filter: Optional[str] = None,
    ) -> List[dict]:
        """
        Embed the query and find the top-K most similar chunks for this user.
        Returns list of chunk dicts with content, metadata, and similarity score.
        """
        # Embed the query
        query_embedding = await DocumentEmbedder.embed_query(query)

        # Build the pgvector similarity search query
        # <=> is cosine distance operator in pgvector
        # We filter by owner_id to enforce row-level security
        if module_filter and module_filter != "general":
            sql = text("""
                SELECT
                    dc.id,
                    dc.content,
                    dc.page_number,
                    dc.section_title,
                    dc.token_count,
                    d.original_filename,
                    d.id as document_id,
                    1 - (dc.embedding <=> :embedding ::vector) as similarity_score
                FROM document_chunks dc
                JOIN documents d ON dc.document_id = d.id
                WHERE dc.owner_id = :owner_id
                  AND dc.embedding IS NOT NULL
                  AND d.status = 'ready'
                  AND d.module_tag = :module_tag
                ORDER BY dc.embedding <=> :embedding ::vector
                LIMIT :top_k
            """)
            result = await db.execute(sql, {
                "embedding": str(query_embedding),
                "owner_id": str(owner_id),
                "module_tag": module_filter,
                "top_k": top_k,
            })
        else:
            sql = text("""
                SELECT
                    dc.id,
                    dc.content,
                    dc.page_number,
                    dc.section_title,
                    dc.token_count,
                    d.original_filename,
                    d.id as document_id,
                    1 - (dc.embedding <=> :embedding ::vector) as similarity_score
                FROM document_chunks dc
                JOIN documents d ON dc.document_id = d.id
                WHERE dc.owner_id = :owner_id
                  AND dc.embedding IS NOT NULL
                  AND d.status = 'ready'
                ORDER BY dc.embedding <=> :embedding ::vector
                LIMIT :top_k
            """)
            result = await db.execute(sql, {
                "embedding": str(query_embedding),
                "owner_id": str(owner_id),
                "top_k": top_k,
            })

        rows = result.mappings().all()
        chunks = [dict(row) for row in rows]

        logger.info(
            "retrieval_complete",
            query_preview=query[:50],
            chunks_found=len(chunks),
            owner_id=str(owner_id),
        )
        return chunks


# ─── Prompt Builder ──────────────────────────────────────────────────────────

class PromptBuilder:
    """
    Constructs the structured prompt sent to the LLM.
    Includes retrieved context with source labels for citation generation.
    """

    SYSTEM_PROMPT = """You are Document Intelligence, an expert AI assistant for corporate document analysis.

Your role is to answer questions using ONLY the information provided in the document excerpts below.
You are helping with: bid preparation, contract analysis, policy compliance, and corporate research.

STRICT RULES:
1. Base your answer EXCLUSIVELY on the provided document excerpts. Do not use outside knowledge.
2. If the excerpts do not contain enough information to answer fully, say so clearly.
3. Always cite your sources using [Source N] notation inline in your answer.
4. Be precise, professional, and structured in your responses.
5. For bid/contract/legal topics, highlight any risks, gaps, or important obligations.
6. If asked for a draft or summary, structure it clearly with headings.

CITATION FORMAT: When referencing information, use [Source 1], [Source 2], etc.
At the end of your answer, list each source used.
"""

    @staticmethod
    def build_prompt(question: str, chunks: List[dict]) -> str:
        """Build the user message with retrieved context embedded."""
        context_parts = []

        for i, chunk in enumerate(chunks, start=1):
            doc_name = chunk.get("original_filename", "Unknown Document")
            page = chunk.get("page_number")
            section = chunk.get("section_title")

            source_label = f"Source {i}: {doc_name}"
            if page:
                source_label += f", Page {page}"
            if section:
                source_label += f", Section: {section}"

            context_parts.append(
                f"[{source_label}]\n{chunk['content']}"
            )

        context = "\n\n---\n\n".join(context_parts)

        return f"""DOCUMENT EXCERPTS:

{context}

---

QUESTION: {question}

Please provide a comprehensive, cited answer based solely on the document excerpts above."""


# ─── LLM Caller ──────────────────────────────────────────────────────────────

class LLMCaller:
    """
    Calls the Groq API with the constructed prompt.
    Groq uses OpenAI-compatible chat completions interface.
    Returns the generated answer and token usage.
    """

    @staticmethod
    async def generate(
        system_prompt: str,
        user_message: str,
        max_tokens: int = 2048,
    ) -> tuple[str, int]:
        """
        Call Groq API. Returns (answer_text, tokens_used).
        Runs in thread executor to avoid blocking async loop.
        """
        import asyncio

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: groq_client.chat.completions.create(
                model=settings.LLM_MODEL,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,   # Low temperature = more factual, consistent answers
            )
        )

        answer = response.choices[0].message.content
        tokens_used = response.usage.prompt_tokens + response.usage.completion_tokens

        return answer, tokens_used

    @staticmethod
    async def generate_stream(
        system_prompt: str,
        user_message: str,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        """Stream response tokens for real-time UI updates."""
        stream = groq_client.chat.completions.create(
            model=settings.LLM_MODEL,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            stream=True,
        )
        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content

        # Dummy with block removed — kept for legacy compatibility
        if False:
        ) as stream:
            for text in stream.text_stream:
                yield text


# ─── Citation Extractor ───────────────────────────────────────────────────────

class CitationExtractor:
    """
    Parses [Source N] references from the LLM answer
    and maps them back to the original document chunks.
    """

    @staticmethod
    def extract(answer: str, chunks: List[dict]) -> List[Citation]:
        """
        Find all [Source N] mentions in the answer and build Citation objects.
        """
        import re
        citations = []
        seen_indices = set()

        # Find all [Source N] patterns (case insensitive)
        pattern = re.compile(r'\[Source\s+(\d+)\]', re.IGNORECASE)
        matches = pattern.finditer(answer)

        for match in matches:
            idx = int(match.group(1)) - 1  # Convert to 0-indexed
            if idx in seen_indices or idx >= len(chunks):
                continue
            seen_indices.add(idx)

            chunk = chunks[idx]
            citations.append(Citation(
                chunk_id=str(chunk.get("id", "")),
                document_id=str(chunk.get("document_id", "")),
                document_name=chunk.get("original_filename", "Unknown"),
                page_number=chunk.get("page_number"),
                section_title=chunk.get("section_title"),
                excerpt=chunk["content"][:300] + "..." if len(chunk["content"]) > 300 else chunk["content"],
                relevance_score=float(chunk.get("similarity_score", 0.0)),
            ))

        return citations


# ─── Main RAG Orchestrator ────────────────────────────────────────────────────

class RAGEngine:
    """
    Orchestrates the full RAG pipeline:
    Question → Retrieve → Build Prompt → Generate → Extract Citations → Return
    """

    def __init__(self):
        self.retriever = Retriever()
        self.prompt_builder = PromptBuilder()
        self.llm_caller = LLMCaller()
        self.citation_extractor = CitationExtractor()

    async def query(
        self,
        question: str,
        owner_id: uuid.UUID,
        db: AsyncSession,
        module: str = "general",
    ) -> RAGResult:
        """
        Full RAG pipeline. Returns a RAGResult with answer, citations, and metrics.
        """
        total_start = time.time()

        # Step 1: Retrieve relevant chunks
        retrieval_start = time.time()
        chunks = await self.retriever.retrieve(
            query=question,
            owner_id=owner_id,
            db=db,
            module_filter=module if module != "general" else None,
        )
        retrieval_time_ms = int((time.time() - retrieval_start) * 1000)

        if not chunks:
            return RAGResult(
                question=question,
                answer=(
                    "I could not find any relevant information in your documents to answer this question. "
                    "Please ensure you have uploaded relevant documents, or try rephrasing your question."
                ),
                citations=[],
                retrieval_time_ms=retrieval_time_ms,
                llm_time_ms=0,
                total_time_ms=int((time.time() - total_start) * 1000),
                tokens_used=0,
                chunks_retrieved=0,
                module=module,
            )

        # Step 2: Build prompt
        user_message = self.prompt_builder.build_prompt(question, chunks)

        # Step 3: Generate answer
        llm_start = time.time()
        answer, tokens_used = await self.llm_caller.generate(
            system_prompt=self.prompt_builder.SYSTEM_PROMPT,
            user_message=user_message,
        )
        llm_time_ms = int((time.time() - llm_start) * 1000)

        # Step 4: Extract citations
        citations = self.citation_extractor.extract(answer, chunks)

        total_time_ms = int((time.time() - total_start) * 1000)

        logger.info(
            "rag_query_complete",
            question_preview=question[:50],
            chunks_retrieved=len(chunks),
            citations_found=len(citations),
            tokens_used=tokens_used,
            total_ms=total_time_ms,
        )

        return RAGResult(
            question=question,
            answer=answer,
            citations=citations,
            retrieval_time_ms=retrieval_time_ms,
            llm_time_ms=llm_time_ms,
            total_time_ms=total_time_ms,
            tokens_used=tokens_used,
            chunks_retrieved=len(chunks),
            module=module,
        )


# Global singleton
rag_engine = RAGEngine()