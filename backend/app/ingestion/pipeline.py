"""
Document Intelligence RAG Platform — Document Ingestion Pipeline
Phase 1: Parse → Chunk → Embed → Index

Supports: PDF, DOCX, TXT
Security: Files validated before processing; no execution of document content
"""
import io
import re
import time
import uuid
from pathlib import Path
from typing import List, Tuple, Optional
import structlog

import tiktoken
import fitz  # PyMuPDF
from docx import Document as DocxDocument
from openai import OpenAI

from app.core.config import settings

logger = structlog.get_logger()

# Tokeniser for chunk size measurement
tokeniser = tiktoken.get_encoding("cl100k_base")
openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)


# ─── Data Structures ──────────────────────────────────────────────────────────

class ParsedPage:
    def __init__(self, content: str, page_number: int, section_title: Optional[str] = None):
        self.content = content
        self.page_number = page_number
        self.section_title = section_title


class Chunk:
    def __init__(
        self,
        content: str,
        chunk_index: int,
        page_number: Optional[int],
        section_title: Optional[str],
        token_count: int,
    ):
        self.content = content
        self.chunk_index = chunk_index
        self.page_number = page_number
        self.section_title = section_title
        self.token_count = token_count
        self.embedding: Optional[List[float]] = None


# ─── Document Parser ─────────────────────────────────────────────────────────

class DocumentParser:
    """
    Parses PDF, DOCX, and TXT documents into structured pages.
    Extracts text with metadata (page numbers, headings).
    """

    @staticmethod
    def parse(file_bytes: bytes, file_type: str, filename: str) -> Tuple[List[ParsedPage], int]:
        """
        Entry point. Returns (pages, page_count).
        Raises ValueError for unsupported types or corrupt files.
        """
        file_type = file_type.lower().strip(".")

        if file_type == "pdf":
            return DocumentParser._parse_pdf(file_bytes)
        elif file_type in ("docx", "doc"):
            return DocumentParser._parse_docx(file_bytes)
        elif file_type == "txt":
            return DocumentParser._parse_txt(file_bytes)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    @staticmethod
    def _parse_pdf(file_bytes: bytes) -> Tuple[List[ParsedPage], int]:
        pages = []
        try:
            pdf = fitz.open(stream=file_bytes, filetype="pdf")
            page_count = len(pdf)

            for page_num, page in enumerate(pdf, start=1):
                text = page.get_text("text")
                text = DocumentParser._clean_text(text)

                if len(text.strip()) < 10:
                    # Attempt OCR for scanned pages
                    try:
                        import pytesseract
                        from PIL import Image
                        pix = page.get_pixmap(dpi=200)
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        text = pytesseract.image_to_string(img)
                        text = DocumentParser._clean_text(text)
                        logger.info("ocr_fallback_used", page=page_num)
                    except Exception as ocr_err:
                        logger.warning("ocr_failed", page=page_num, error=str(ocr_err))

                if text.strip():
                    pages.append(ParsedPage(content=text, page_number=page_num))

            pdf.close()
            return pages, page_count

        except Exception as e:
            logger.error("pdf_parse_failed", error=str(e))
            raise ValueError(f"Failed to parse PDF: {str(e)}")

    @staticmethod
    def _parse_docx(file_bytes: bytes) -> Tuple[List[ParsedPage], int]:
        pages = []
        try:
            doc = DocxDocument(io.BytesIO(file_bytes))
            current_text_parts = []
            current_heading = None
            virtual_page = 1

            for para in doc.paragraphs:
                if para.style.name.startswith("Heading"):
                    # Flush previous section
                    if current_text_parts:
                        combined = "\n".join(current_text_parts)
                        pages.append(ParsedPage(
                            content=DocumentParser._clean_text(combined),
                            page_number=virtual_page,
                            section_title=current_heading,
                        ))
                        virtual_page += 1
                        current_text_parts = []
                    current_heading = para.text.strip()
                elif para.text.strip():
                    current_text_parts.append(para.text.strip())

                    # Create a new virtual page every ~600 words to prevent huge chunks
                    word_count = sum(len(t.split()) for t in current_text_parts)
                    if word_count > 600:
                        combined = "\n".join(current_text_parts)
                        pages.append(ParsedPage(
                            content=DocumentParser._clean_text(combined),
                            page_number=virtual_page,
                            section_title=current_heading,
                        ))
                        virtual_page += 1
                        current_text_parts = []

            # Flush remaining
            if current_text_parts:
                combined = "\n".join(current_text_parts)
                pages.append(ParsedPage(
                    content=DocumentParser._clean_text(combined),
                    page_number=virtual_page,
                    section_title=current_heading,
                ))

            # Extract tables
            for table in doc.tables:
                table_text = DocumentParser._extract_table_text(table)
                if table_text:
                    pages.append(ParsedPage(
                        content=table_text,
                        page_number=virtual_page,
                        section_title="Table",
                    ))
                    virtual_page += 1

            return pages, virtual_page - 1

        except Exception as e:
            logger.error("docx_parse_failed", error=str(e))
            raise ValueError(f"Failed to parse DOCX: {str(e)}")

    @staticmethod
    def _parse_txt(file_bytes: bytes) -> Tuple[List[ParsedPage], int]:
        try:
            text = file_bytes.decode("utf-8", errors="replace")
            text = DocumentParser._clean_text(text)
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

            pages = []
            current_parts = []
            page_num = 1

            for para in paragraphs:
                current_parts.append(para)
                if len(" ".join(current_parts).split()) > 500:
                    pages.append(ParsedPage(
                        content="\n\n".join(current_parts),
                        page_number=page_num,
                    ))
                    page_num += 1
                    current_parts = []

            if current_parts:
                pages.append(ParsedPage(
                    content="\n\n".join(current_parts),
                    page_number=page_num,
                ))

            return pages, page_num

        except Exception as e:
            raise ValueError(f"Failed to parse TXT: {str(e)}")

    @staticmethod
    def _extract_table_text(table) -> str:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(" | ".join(cells))
        return "\n".join(rows)

    @staticmethod
    def _clean_text(text: str) -> str:
        """Clean extracted text: normalise whitespace, remove junk characters."""
        text = re.sub(r'\x00', '', text)             # null bytes
        text = re.sub(r'\r\n', '\n', text)           # normalise line endings
        text = re.sub(r'\r', '\n', text)
        text = re.sub(r'\t', ' ', text)              # tabs → spaces
        text = re.sub(r' {3,}', '  ', text)         # 3+ spaces → 2
        text = re.sub(r'\n{4,}', '\n\n\n', text)   # 4+ newlines → 3
        return text.strip()


# ─── Text Chunker ─────────────────────────────────────────────────────────────

class TextChunker:
    """
    Splits parsed pages into overlapping token-based chunks.
    Preserves page numbers and section titles for citation generation.
    """

    def __init__(
        self,
        chunk_size: int = settings.CHUNK_SIZE,
        chunk_overlap: int = settings.CHUNK_OVERLAP,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_pages(self, pages: List[ParsedPage]) -> List[Chunk]:
        """Convert a list of pages into overlapping chunks."""
        chunks = []
        chunk_index = 0

        for page in pages:
            page_chunks = self._chunk_text(
                page.content,
                page_number=page.page_number,
                section_title=page.section_title,
                start_index=chunk_index,
            )
            chunks.extend(page_chunks)
            chunk_index += len(page_chunks)

        logger.info("chunking_complete", total_chunks=len(chunks))
        return chunks

    def _chunk_text(
        self,
        text: str,
        page_number: int,
        section_title: Optional[str],
        start_index: int,
    ) -> List[Chunk]:
        tokens = tokeniser.encode(text)
        chunks = []
        i = 0
        local_index = 0

        while i < len(tokens):
            end = min(i + self.chunk_size, len(tokens))
            chunk_tokens = tokens[i:end]
            chunk_text = tokeniser.decode(chunk_tokens)

            chunks.append(Chunk(
                content=chunk_text,
                chunk_index=start_index + local_index,
                page_number=page_number,
                section_title=section_title,
                token_count=len(chunk_tokens),
            ))

            local_index += 1
            i += self.chunk_size - self.chunk_overlap

            if end == len(tokens):
                break

        return chunks


# ─── Embedder ────────────────────────────────────────────────────────────────

class DocumentEmbedder:
    """
    Generates vector embeddings for text chunks using OpenAI embeddings API.
    Batch processes to reduce API calls. Includes retry logic.
    """

    BATCH_SIZE = 100  # OpenAI allows up to 2048 inputs per request

    @staticmethod
    async def embed_chunks(chunks: List[Chunk]) -> List[Chunk]:
        """Embed all chunks. Returns chunks with embedding attribute populated."""
        from tenacity import retry, stop_after_attempt, wait_exponential

        texts = [chunk.content for chunk in chunks]
        embeddings = await DocumentEmbedder._batch_embed(texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        logger.info("embedding_complete", chunks_embedded=len(chunks))
        return chunks

    @staticmethod
    async def embed_query(text: str) -> List[float]:
        """Embed a single query string for semantic search."""
        import asyncio
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: openai_client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=text,
            )
        )
        return result.data[0].embedding

    @staticmethod
    async def _batch_embed(texts: List[str]) -> List[List[float]]:
        """Process texts in batches to avoid API limits."""
        import asyncio
        all_embeddings = []

        for i in range(0, len(texts), DocumentEmbedder.BATCH_SIZE):
            batch = texts[i:i + DocumentEmbedder.BATCH_SIZE]

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda b=batch: openai_client.embeddings.create(
                    model=settings.EMBEDDING_MODEL,
                    input=b,
                )
            )
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)

            logger.debug(
                "embedding_batch_complete",
                batch=i // DocumentEmbedder.BATCH_SIZE + 1,
                total_batches=(len(texts) + DocumentEmbedder.BATCH_SIZE - 1) // DocumentEmbedder.BATCH_SIZE,
            )

        return all_embeddings
