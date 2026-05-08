"""
Document Intelligence RAG Platform — Documents API Routes
POST /documents/upload, GET /documents/, DELETE /documents/{id}
"""
import base64
import uuid
import mimetypes
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User, Document
from app.storage.minio_client import storage_client

logger = structlog.get_logger()
router = APIRouter(prefix="/documents", tags=["Documents"])


# ─── Schemas ─────────────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    page_count: Optional[int]
    module_tag: Optional[str]
    created_at: datetime
    error_message: Optional[str]


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int


# ─── Routes ──────────────────────────────────────────────────────────────────

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile = File(...),
    module_tag: Optional[str] = Form(default="general"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a document for ingestion into the RAG knowledge base.
    Processing is async — document status starts as 'pending' then 'processing' then 'ready'.
    """
    # Validate file type
    file_ext = _get_extension(file.filename)
    if file_ext not in settings.ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{file_ext}' not supported. Allowed: {settings.ALLOWED_FILE_TYPES}",
        )

    # Read file and validate size
    file_bytes = await file.read()
    if len(file_bytes) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE_MB}MB",
        )

    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Generate unique storage path
    doc_id = uuid.uuid4()
    storage_filename = f"{current_user.id}/{doc_id}/{file.filename}"

    # Upload to MinIO/S3
    try:
        await storage_client.upload(
            bucket=settings.MINIO_BUCKET_NAME,
            key=storage_filename,
            data=file_bytes,
            content_type=file.content_type or "application/octet-stream",
        )
    except Exception as e:
        logger.error("storage_upload_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to store document")

    # Create DB record
    document = Document(
        id=doc_id,
        owner_id=current_user.id,
        filename=storage_filename,
        original_filename=file.filename,
        file_type=file_ext,
        file_size=len(file_bytes),
        storage_path=storage_filename,
        status="pending",
        module_tag=module_tag or "general",
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Queue async ingestion task
    try:
        from app.ingestion.tasks import ingest_document
        ingest_document.delay(
            document_id=str(doc_id),
            file_bytes_b64=base64.b64encode(file_bytes).decode(),
            file_type=file_ext,
            filename=file.filename,
        )
    except Exception as e:
        logger.error("task_queue_failed", error=str(e))
        # Update status but don't fail — can retry manually
        document.status = "failed"
        document.error_message = "Task queue unavailable"
        await db.commit()

    logger.info(
        "document_uploaded",
        document_id=str(doc_id),
        filename=file.filename,
        user_id=str(current_user.id),
    )
    return _doc_to_response(document)


@router.get("/", response_model=DocumentListResponse)
async def list_documents(
    status_filter: Optional[str] = None,
    module_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all documents in the user's knowledge base."""
    query = select(Document).where(Document.owner_id == current_user.id)

    if status_filter:
        query = query.where(Document.status == status_filter)
    if module_filter:
        query = query.where(Document.module_tag == module_filter)

    query = query.order_by(Document.created_at.desc())
    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentListResponse(
        documents=[_doc_to_response(d) for d in documents],
        total=len(documents),
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single document by ID."""
    doc = await _get_owned_document(document_id, current_user.id, db)
    return _doc_to_response(doc)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a document and all its associated chunks from the knowledge base.
    Also removes the file from object storage.
    """
    doc = await _get_owned_document(document_id, current_user.id, db)

    # Delete from object storage
    try:
        await storage_client.delete(
            bucket=settings.MINIO_BUCKET_NAME,
            key=doc.storage_path,
        )
    except Exception as e:
        logger.warning("storage_delete_failed", document_id=document_id, error=str(e))

    # Delete from DB (cascade deletes chunks)
    await db.delete(doc)
    await db.commit()

    logger.info("document_deleted", document_id=document_id, user_id=str(current_user.id))


# ─── Helpers ─────────────────────────────────────────────────────────────────

async def _get_owned_document(
    document_id: str,
    owner_id: uuid.UUID,
    db: AsyncSession,
) -> Document:
    """Fetch a document verifying ownership. Raises 404 if not found or not owned."""
    try:
        doc_uuid = uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document ID format")

    result = await db.execute(
        select(Document).where(
            Document.id == doc_uuid,
            Document.owner_id == owner_id,  # Row-level security enforced here
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def _get_extension(filename: str) -> str:
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower()


def _doc_to_response(doc: Document) -> DocumentResponse:
    return DocumentResponse(
        id=str(doc.id),
        filename=doc.filename,
        original_filename=doc.original_filename,
        file_type=doc.file_type,
        file_size=doc.file_size,
        status=doc.status,
        chunk_count=doc.chunk_count,
        page_count=doc.page_count,
        module_tag=doc.module_tag,
        created_at=doc.created_at,
        error_message=doc.error_message,
    )
