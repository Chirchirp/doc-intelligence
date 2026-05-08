# Phase 1 — Technical Documentation
## Document Intelligence RAG Platform

**Version:** 0.1.0  
**Status:** MVP  
**Classification:** Confidential  
**Last Updated:** 2025  

---

## 1. Architecture Overview

Phase 1 implements a single-tenant RAG pipeline across five layers:

```
Layer 5 — React Frontend (Port 3000)
Layer 4 — FastAPI + JWT Auth (Port 8000)
Layer 3 — RAG Engine (Retriever + LLM Caller + Citation Extractor)
Layer 2 — pgvector (Semantic Search) + Redis (Task Queue)
Layer 1 — Document Ingestion (Parser → Chunker → Embedder → Indexer)
Layer 0 — MinIO Object Storage (Port 9000)
```

---

## 2. Document Ingestion Pipeline

### 2.1 Flow

```
User Upload → File Validation → MinIO Storage → DB Record Created
     → Celery Task Queued → Parser → Chunker → Embedder → pgvector Index
```

### 2.2 Parser (`app/ingestion/pipeline.py → DocumentParser`)

| File Type | Library | OCR Fallback |
|---|---|---|
| PDF | PyMuPDF (fitz) | Tesseract (for scanned pages) |
| DOCX | python-docx | N/A |
| TXT | Python built-in | N/A |

Output: `List[ParsedPage]` — each page has `content`, `page_number`, `section_title`.

### 2.3 Chunker (`TextChunker`)

- Token-based chunking using `tiktoken` (cl100k_base encoding)
- Default: **500 tokens** per chunk, **50-token overlap**
- Overlap prevents context loss at chunk boundaries
- Each chunk retains `page_number` and `section_title` for citation generation

### 2.4 Embedder (`DocumentEmbedder`)

- Model: `text-embedding-3-small` (OpenAI)
- Dimensions: 1536
- Batch size: 100 chunks per API call
- Output: 1536-dimensional float vector per chunk

### 2.5 Vector Storage (pgvector)

Schema: `document_chunks` table
- `embedding` column: `vector(1536)` type via pgvector
- Cosine similarity search using `<=>` operator
- Filtered by `owner_id` for data isolation (row-level security)

---

## 3. RAG Query Engine

### 3.1 Flow

```
User Question → Embed Query → Cosine Similarity Search (top-5 chunks)
     → Build Prompt with Context → Claude API Call → Extract Citations
     → Return RAGResult → Persist QueryLog → Return to UI
```

### 3.2 Retriever

```python
# pgvector similarity search (simplified)
SELECT content, page_number, original_filename,
       1 - (embedding <=> :query_embedding) as similarity_score
FROM document_chunks
WHERE owner_id = :user_id    -- Row-level security
  AND d.status = 'ready'
ORDER BY embedding <=> :query_embedding
LIMIT 5
```

`owner_id` filter ensures users never retrieve other users' document chunks.

### 3.3 Prompt Structure

```
SYSTEM: Expert document analysis assistant. Answer ONLY from provided excerpts. Cite sources.

USER:
[Source 1: filename.pdf, Page 3, Section: Introduction]
<chunk content>

[Source 2: contract.docx, Page 12]
<chunk content>

QUESTION: <user question>

Please provide a comprehensive, cited answer...
```

### 3.4 Citation Extraction

Regex pattern: `\[Source\s+(\d+)\]` (case-insensitive)
- Maps Source N references back to chunk metadata
- Deduplicates repeated references
- Ignores out-of-range indices gracefully

---

## 4. Data Model

### 4.1 Entity Relationship

```
users (1) ─────────── (many) documents
users (1) ─────────── (many) query_logs
documents (1) ──────── (many) document_chunks
```

### 4.2 Key Tables

**users**
```sql
id UUID PK, email VARCHAR UNIQUE, hashed_password VARCHAR,
full_name VARCHAR, role ENUM(admin|manager|viewer),
organisation VARCHAR, is_active BOOLEAN, created_at TIMESTAMPTZ
```

**documents**
```sql
id UUID PK, owner_id UUID FK → users.id,
original_filename VARCHAR, file_type VARCHAR, file_size BIGINT,
storage_path VARCHAR, status ENUM(pending|processing|ready|failed),
chunk_count INT, page_count INT, module_tag ENUM(...), created_at TIMESTAMPTZ
```

**document_chunks**
```sql
id UUID PK, document_id UUID FK → documents.id,
owner_id UUID FK → users.id,
content TEXT, chunk_index INT, token_count INT,
page_number INT, section_title VARCHAR,
embedding vector(1536), created_at TIMESTAMPTZ
```

**query_logs** (audit trail)
```sql
id UUID PK, user_id UUID FK → users.id,
question TEXT, answer TEXT, citations JSONB,
module VARCHAR, retrieval_time_ms INT, llm_time_ms INT,
tokens_used INT, feedback INT, created_at TIMESTAMPTZ
```

---

## 5. Security Controls (Phase 1)

| Control | Implementation |
|---|---|
| Authentication | JWT (HS256), 30-min access + 7-day refresh tokens |
| Password hashing | bcrypt, 12 rounds |
| Row-level security | `owner_id` filter on ALL database queries |
| File validation | Type whitelist + size limit (50MB) enforced server-side |
| Input sanitisation | Pydantic validation on all request bodies |
| Security headers | X-Frame-Options, X-Content-Type-Options, HSTS |
| Secret management | Environment variables only; nothing in codebase |
| Transport | TLS 1.3 required in staging/production (via reverse proxy) |

---

## 6. API Error Codes

| HTTP Code | Meaning |
|---|---|
| 400 | Bad request — invalid input, wrong file type, empty file |
| 401 | Unauthenticated — missing or expired JWT |
| 403 | Forbidden — insufficient role or deactivated account |
| 404 | Resource not found — document or query not found (or belongs to another user) |
| 413 | File too large — exceeds 50MB limit |
| 422 | Validation error — Pydantic schema mismatch |
| 429 | Rate limit exceeded — 60 requests/minute |
| 500 | Internal server error — check backend logs |

---

## 7. Performance Characteristics (Phase 1 Targets)

| Metric | Target |
|---|---|
| Document upload → ready | < 2 min for 50-page PDF |
| Query end-to-end latency | < 10 seconds (retrieval + LLM) |
| Retrieval time | < 500ms |
| LLM response time | 2–8 seconds (varies with answer length) |
| Concurrent users | 5–10 (single instance) |
| Documents per user | 100+ |

---

## 8. Environment Variables Reference

See `.env.example` for full list. Critical variables:

| Variable | Description | Required |
|---|---|---|
| `ANTHROPIC_API_KEY` | Anthropic Claude API key | Yes |
| `OPENAI_API_KEY` | OpenAI embeddings API key | Yes |
| `SECRET_KEY` | App secret (sessions) | Yes |
| `JWT_SECRET_KEY` | JWT signing secret | Yes |
| `POSTGRES_PASSWORD` | Database password | Yes |
| `REDIS_PASSWORD` | Redis auth password | Yes |
| `MINIO_ROOT_PASSWORD` | Object storage password | Yes |
| `CHUNK_SIZE` | Tokens per chunk (default: 500) | No |
| `TOP_K_RETRIEVAL` | Chunks retrieved per query (default: 5) | No |

---

## 9. Deployment Checklist (Phase 1 Staging)

- [ ] All `.env` passwords changed from defaults
- [ ] `SECRET_KEY` and `JWT_SECRET_KEY` are 64+ random chars
- [ ] `DEBUG=false` in `.env`
- [ ] `CORS_ORIGINS` set to actual frontend domain
- [ ] HTTPS configured via reverse proxy
- [ ] Docker containers running and healthy (`docker compose ps`)
- [ ] Health check passing: `GET /health` returns `{"status": "ok"}`
- [ ] At least 1 test document uploaded and queried successfully
- [ ] Backend logs show no error-level messages

---

## 10. Known Limitations (Phase 1)

- Single-tenant only (one organisation, one user context)
- No RBAC — all authenticated users have full access
- No multi-user document sharing
- Scanned PDFs with low DPI may have degraded OCR quality
- No streaming responses (full answer before display)
- No query result caching
- Rate limiting is per-application, not per-user

All above limitations are addressed in Phase 2.

---

*Document Intelligence RAG Platform · Phase 1 Technical Documentation · Confidential*
