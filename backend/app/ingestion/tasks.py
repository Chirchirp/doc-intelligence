"""
Document Intelligence RAG Platform — Celery Ingestion Tasks
Async document processing: parse → chunk → embed → index
"""
import asyncio
import uuid
from celery import Task
import structlog

from app.core.celery_app import celery_app
from app.core.config import settings

logger = structlog.get_logger()


class DatabaseTask(Task):
    """Base task class that manages async DB sessions."""
    _db = None

    def get_session(self):
        from app.core.database import AsyncSessionLocal
        return AsyncSessionLocal()


@celery_app.task(
    bind=True,
    base=DatabaseTask,
    name="app.ingestion.tasks.ingest_document",
    max_retries=3,
    default_retry_delay=30,
)
def ingest_document(self, document_id: str, file_bytes_b64: str, file_type: str, filename: str):
    """
    Celery task: Process a document through the full ingestion pipeline.
    1. Parse → 2. Chunk → 3. Embed → 4. Store in pgvector
    """
    import base64
    from sqlalchemy import update as sa_update

    asyncio.run(_async_ingest(
        task=self,
        document_id=document_id,
        file_bytes=base64.b64decode(file_bytes_b64),
        file_type=file_type,
        filename=filename,
    ))


async def _async_ingest(task, document_id: str, file_bytes: bytes, file_type: str, filename: str):
    """Async implementation of the ingestion pipeline."""
    from app.core.database import AsyncSessionLocal
    from app.models.user import Document, DocumentChunk
    from app.ingestion.pipeline import DocumentParser, TextChunker, DocumentEmbedder
    from sqlalchemy import select, update
    import uuid

    doc_uuid = uuid.UUID(document_id)

    async with AsyncSessionLocal() as db:
        # Mark document as processing
        await db.execute(
            update(Document)
            .where(Document.id == doc_uuid)
            .values(status="processing")
        )
        await db.commit()

        try:
            logger.info("ingestion_started", document_id=document_id, file_type=file_type)

            # Step 1: Parse
            parser = DocumentParser()
            pages, page_count = parser.parse(file_bytes, file_type, filename)
            logger.info("parsing_complete", document_id=document_id, pages=page_count)

            # Step 2: Chunk
            chunker = TextChunker()
            chunks = chunker.chunk_pages(pages)
            logger.info("chunking_complete", document_id=document_id, chunks=len(chunks))

            # Step 3: Embed
            chunks = await DocumentEmbedder.embed_chunks(chunks)
            logger.info("embedding_complete", document_id=document_id)

            # Step 4: Get owner_id from document
            result = await db.execute(select(Document).where(Document.id == doc_uuid))
            doc = result.scalar_one()

            # Step 5: Store chunks in pgvector
            db_chunks = [
                DocumentChunk(
                    id=uuid.uuid4(),
                    document_id=doc_uuid,
                    owner_id=doc.owner_id,
                    content=chunk.content,
                    chunk_index=chunk.chunk_index,
                    token_count=chunk.token_count,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                    embedding=chunk.embedding,
                )
                for chunk in chunks
            ]

            db.add_all(db_chunks)

            # Update document status
            await db.execute(
                update(Document)
                .where(Document.id == doc_uuid)
                .values(
                    status="ready",
                    chunk_count=len(chunks),
                    page_count=page_count,
                    error_message=None,
                )
            )

            await db.commit()
            logger.info("ingestion_complete", document_id=document_id, chunks=len(chunks))

        except Exception as e:
            logger.error("ingestion_failed", document_id=document_id, error=str(e))
            await db.execute(
                update(Document)
                .where(Document.id == doc_uuid)
                .values(status="failed", error_message=str(e)[:500])
            )
            await db.commit()
            raise task.retry(exc=e)
