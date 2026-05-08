"""
Document Intelligence RAG Platform — Phase 1 Tests
Unit tests for ingestion pipeline, RAG engine, and API endpoints
"""
import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock, patch


# ─── Ingestion Pipeline Tests ─────────────────────────────────────────────────

class TestDocumentParser:
    def test_parse_txt_returns_pages(self):
        from app.ingestion.pipeline import DocumentParser
        sample_text = b"This is the first paragraph.\n\nThis is the second paragraph with more content here."
        pages, count = DocumentParser.parse(sample_text, "txt", "test.txt")
        assert len(pages) > 0
        assert count > 0
        assert all(hasattr(p, "content") for p in pages)

    def test_parse_unsupported_type_raises(self):
        from app.ingestion.pipeline import DocumentParser
        with pytest.raises(ValueError, match="Unsupported file type"):
            DocumentParser.parse(b"data", "xyz", "file.xyz")

    def test_clean_text_removes_null_bytes(self):
        from app.ingestion.pipeline import DocumentParser
        dirty = "Hello\x00World\r\nTest"
        clean = DocumentParser._clean_text(dirty)
        assert "\x00" not in clean
        assert "\r" not in clean

    def test_parse_empty_txt(self):
        from app.ingestion.pipeline import DocumentParser
        pages, count = DocumentParser.parse(b"", "txt", "empty.txt")
        assert pages == [] or all(p.content.strip() == "" for p in pages)


class TestTextChunker:
    def test_chunks_long_text(self):
        from app.ingestion.pipeline import TextChunker, ParsedPage
        chunker = TextChunker(chunk_size=50, chunk_overlap=10)
        pages = [ParsedPage(content="word " * 200, page_number=1)]
        chunks = chunker.chunk_pages(pages)
        assert len(chunks) > 1

    def test_chunk_preserves_page_number(self):
        from app.ingestion.pipeline import TextChunker, ParsedPage
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        pages = [ParsedPage(content="test content " * 50, page_number=5)]
        chunks = chunker.chunk_pages(pages)
        assert all(c.page_number == 5 for c in chunks)

    def test_chunk_indices_sequential(self):
        from app.ingestion.pipeline import TextChunker, ParsedPage
        chunker = TextChunker(chunk_size=50, chunk_overlap=10)
        pages = [ParsedPage(content="word " * 100, page_number=1)]
        chunks = chunker.chunk_pages(pages)
        indices = [c.chunk_index for c in chunks]
        assert indices == list(range(len(chunks)))

    def test_short_text_single_chunk(self):
        from app.ingestion.pipeline import TextChunker, ParsedPage
        chunker = TextChunker(chunk_size=500, chunk_overlap=50)
        pages = [ParsedPage(content="short text", page_number=1)]
        chunks = chunker.chunk_pages(pages)
        assert len(chunks) == 1


# ─── Citation Extractor Tests ─────────────────────────────────────────────────

class TestCitationExtractor:
    def test_extracts_cited_sources(self):
        from app.rag.engine import CitationExtractor
        answer = "The requirement is X [Source 1]. Also Y [Source 2]."
        chunks = [
            {"id": str(uuid.uuid4()), "document_id": str(uuid.uuid4()),
             "original_filename": "doc1.pdf", "page_number": 1,
             "section_title": None, "content": "content 1", "similarity_score": 0.9},
            {"id": str(uuid.uuid4()), "document_id": str(uuid.uuid4()),
             "original_filename": "doc2.pdf", "page_number": 2,
             "section_title": None, "content": "content 2", "similarity_score": 0.8},
        ]
        citations = CitationExtractor.extract(answer, chunks)
        assert len(citations) == 2
        assert citations[0].document_name == "doc1.pdf"
        assert citations[1].document_name == "doc2.pdf"

    def test_no_citations_returns_empty(self):
        from app.rag.engine import CitationExtractor
        answer = "Here is the answer with no source references."
        citations = CitationExtractor.extract(answer, [])
        assert citations == []

    def test_duplicate_citations_deduplicated(self):
        from app.rag.engine import CitationExtractor
        answer = "As noted [Source 1], and again [Source 1]."
        chunks = [
            {"id": str(uuid.uuid4()), "document_id": str(uuid.uuid4()),
             "original_filename": "doc1.pdf", "page_number": 1,
             "section_title": None, "content": "content", "similarity_score": 0.9},
        ]
        citations = CitationExtractor.extract(answer, chunks)
        assert len(citations) == 1

    def test_out_of_range_source_ignored(self):
        from app.rag.engine import CitationExtractor
        answer = "See [Source 99] for details."
        chunks = [
            {"id": str(uuid.uuid4()), "document_id": str(uuid.uuid4()),
             "original_filename": "doc1.pdf", "page_number": 1,
             "section_title": None, "content": "content", "similarity_score": 0.9},
        ]
        citations = CitationExtractor.extract(answer, chunks)
        assert citations == []


# ─── Security Tests ───────────────────────────────────────────────────────────

class TestSecurity:
    def test_password_hash_and_verify(self):
        from app.core.security import hash_password, verify_password
        pw = "TestPassword123"
        hashed = hash_password(pw)
        assert hashed != pw
        assert verify_password(pw, hashed)
        assert not verify_password("WrongPassword", hashed)

    def test_access_token_creates_valid_jwt(self):
        from app.core.security import create_access_token, decode_token
        token = create_access_token({"sub": "user-123", "email": "test@test.com"})
        payload = decode_token(token)
        assert payload["sub"] == "user-123"
        assert payload["type"] == "access"

    def test_refresh_token_type_is_refresh(self):
        from app.core.security import create_refresh_token, decode_token
        token = create_refresh_token({"sub": "user-456"})
        payload = decode_token(token)
        assert payload["type"] == "refresh"

    def test_invalid_token_raises_401(self):
        from fastapi import HTTPException
        from app.core.security import decode_token
        with pytest.raises(HTTPException) as exc_info:
            decode_token("not.a.valid.token")
        assert exc_info.value.status_code == 401


# ─── Prompt Builder Tests ─────────────────────────────────────────────────────

class TestPromptBuilder:
    def test_prompt_includes_all_sources(self):
        from app.rag.engine import PromptBuilder
        chunks = [
            {"content": "chunk A content", "original_filename": "doc_a.pdf",
             "page_number": 1, "section_title": "Introduction"},
            {"content": "chunk B content", "original_filename": "doc_b.pdf",
             "page_number": 5, "section_title": None},
        ]
        prompt = PromptBuilder.build_prompt("What does this say?", chunks)
        assert "Source 1" in prompt
        assert "Source 2" in prompt
        assert "doc_a.pdf" in prompt
        assert "doc_b.pdf" in prompt
        assert "chunk A content" in prompt

    def test_prompt_includes_question(self):
        from app.rag.engine import PromptBuilder
        question = "What are the payment terms?"
        prompt = PromptBuilder.build_prompt(question, [])
        assert question in prompt
