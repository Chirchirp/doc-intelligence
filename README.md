# Document Intelligence RAG Platform
### Phase 1 MVP — Installation & Setup Guide

> *"Start small. Prove value. Build big."*

---

## What This Is

A production-grade **Retrieval-Augmented Generation (RAG)** platform that ingests your organisation's documents and answers complex questions with grounded, cited responses — drawing exclusively from YOUR knowledge base.

**Phase 1 Focus:** Bid & Tender Intelligence (highest ROI module)

**Core capability:** Upload PDFs, DOCX, and TXT files → ask questions in plain English → receive cited answers backed by your own documents.

---

## Prerequisites

Before you start, ensure you have the following installed:

| Requirement | Version | Check |
|---|---|---|
| Docker Desktop | 24.0+ | `docker --version` |
| Docker Compose | 2.20+ | `docker compose version` |
| Git | Any | `git --version` |
| Node.js (for local dev) | 20+ | `node --version` |
| Python (for local dev) | 3.11+ | `python --version` |

You will also need:
- An **Anthropic API key** — [console.anthropic.com](https://console.anthropic.com)
- An **OpenAI API key** (for embeddings) — [platform.openai.com](https://platform.openai.com)

---

## Quick Start (Docker — Recommended)

### Step 1 — Clone the repository

```bash
git clone https://github.com/your-org/doc-intelligence.git
cd doc-intelligence
```

### Step 2 — Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in the required values:

```env
# Required — get from https://console.anthropic.com
ANTHROPIC_API_KEY=sk-ant-your-key-here

# Required — get from https://platform.openai.com
OPENAI_API_KEY=sk-your-openai-key-here

# Required — change ALL passwords before any deployment
SECRET_KEY=generate-a-random-64-char-string-here
JWT_SECRET_KEY=another-random-64-char-string-here
POSTGRES_PASSWORD=choose-a-strong-password
REDIS_PASSWORD=choose-a-strong-password
MINIO_ROOT_PASSWORD=choose-a-strong-password
```

> **Security note:** Never commit your `.env` file. It is already in `.gitignore`.

To generate secure random keys:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Step 3 — Build and start all services

```bash
docker compose up --build
```

This will start:
- **PostgreSQL + pgvector** (port 5432) — document metadata and vector embeddings
- **Redis** (port 6379) — async task queue
- **MinIO** (port 9000/9001) — local file object storage
- **FastAPI backend** (port 8000) — REST API
- **Celery worker** — async document ingestion
- **React frontend** (port 3000) — web interface

First build takes 3–5 minutes. Subsequent starts are much faster.

### Step 4 — Open the application

| Service | URL |
|---|---|
| **Web App** | http://localhost:3000 |
| **API Docs** (Swagger) | http://localhost:8000/api/docs |
| **MinIO Console** | http://localhost:9001 |
| **API Health Check** | http://localhost:8000/health |

### Step 5 — Create your first account

1. Navigate to http://localhost:3000
2. Click **"Create one"** on the login page
3. Register with your email, name, and a strong password
4. You will be automatically logged in and redirected to the dashboard

---

## Local Development Setup (Without Docker)

Use this for active development with hot reloading.

### Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate       # macOS/Linux
# or: venv\Scripts\activate    # Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp ../.env.example .env
# Edit .env with your values

# Start PostgreSQL + Redis + MinIO (still needs Docker for these services)
docker compose up postgres redis minio -d

# Run database migrations / create tables
python -c "import asyncio; from app.core.database import create_tables; asyncio.run(create_tables())"

# Start the API server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# In a separate terminal: start Celery worker
celery -A app.core.celery_app worker --loglevel=info
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Set API URL
echo "VITE_API_URL=http://localhost:8000" > .env.local

# Start development server
npm run dev
```

Frontend will be available at http://localhost:3000 with hot reloading.

---

## Running Tests

### Backend Tests

```bash
cd backend
source venv/bin/activate

# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=html

# Run a specific test file
pytest tests/test_phase1.py -v

# Run tests in watch mode
pytest-watch
```

### Frontend Type Check

```bash
cd frontend
npm run type-check
npm run lint
```

---

## How To Use the Platform

### 1. Upload Documents

1. Navigate to **Documents** in the sidebar
2. Select the **Module** that matches your document type (e.g., "Bid & Tender")
3. Drag and drop your PDF, DOCX, or TXT files into the upload zone
4. Wait for status to change from **processing** → **ready** (usually 30–120 seconds depending on file size)

**Supported formats:** PDF, DOCX, TXT (up to 50MB per file)

### 2. Ask Questions

1. Navigate to **Ask AI** in the sidebar
2. Select the module to search (or "All Documents" for cross-document search)
3. Type your question in the input box and press Enter
4. The AI will return a cited answer — click any source badge to see the exact excerpt used

**Example questions for Bid & Tender:**
- *"What are the mandatory technical requirements in this RFP?"*
- *"What evaluation criteria will be used to score bids?"*
- *"Summarise the key deliverables and timelines"*
- *"What are the insurance and compliance requirements?"*
- *"Draft an executive summary section based on our capabilities"*

### 3. Review Citations

Every answer includes clickable source badges. Click a source to see:
- The exact document excerpt used
- Page number and section reference
- Relevance score

---

## Project Structure

```
doc-intelligence/
├── backend/
│   ├── app/
│   │   ├── api/          # Route handlers (auth, documents, query)
│   │   ├── core/         # Config, security, database, celery
│   │   ├── ingestion/    # Parser, chunker, embedder, tasks
│   │   ├── models/       # SQLAlchemy ORM models
│   │   ├── rag/          # Retriever, prompt builder, LLM, citations
│   │   ├── storage/      # MinIO/S3 client
│   │   └── main.py       # FastAPI app entry point
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/   # Reusable UI components
│   │   ├── hooks/        # Zustand stores
│   │   ├── pages/        # Dashboard, Documents, Chat, Auth
│   │   ├── types/        # TypeScript type definitions
│   │   └── utils/        # API client
│   ├── package.json
│   └── Dockerfile
├── docs/
│   ├── PHASE1_TECHNICAL.md
│   └── USER_GUIDE.md
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## API Reference

The FastAPI backend auto-generates interactive API documentation.

**Swagger UI:** http://localhost:8000/api/docs (development only)

### Key Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | Create new user account |
| POST | `/api/v1/auth/login` | Login and receive JWT tokens |
| GET | `/api/v1/auth/me` | Get current user profile |
| POST | `/api/v1/documents/upload` | Upload document for ingestion |
| GET | `/api/v1/documents/` | List all documents |
| DELETE | `/api/v1/documents/{id}` | Delete document and its vectors |
| POST | `/api/v1/query/` | Submit question to RAG engine |
| GET | `/api/v1/query/history` | Get past queries |
| POST | `/api/v1/query/{id}/feedback` | Submit thumbs up/down feedback |
| GET | `/health` | Service health check |

**Authentication:** All endpoints except `/auth/register` and `/auth/login` require a JWT Bearer token in the `Authorization` header.

---

## Troubleshooting

### Services won't start

```bash
# Check what's running
docker compose ps

# View logs for a specific service
docker compose logs backend --follow
docker compose logs celery_worker --follow
docker compose logs postgres --follow

# Restart a specific service
docker compose restart backend
```

### Documents stuck in "processing"

```bash
# Check Celery worker logs
docker compose logs celery_worker --follow

# Verify Redis connection
docker compose exec redis redis-cli -a your_redis_password ping

# Manually check document status via API
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/v1/documents/
```

### Embedding or LLM errors

- Verify your `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` are correctly set in `.env`
- Check API key validity at their respective consoles
- Inspect backend logs: `docker compose logs backend --follow`

### Database errors on startup

```bash
# Reset and recreate database (⚠️ deletes all data)
docker compose down -v
docker compose up --build
```

### Port conflicts

If ports 3000, 8000, 5432, 6379 are already in use, edit `docker-compose.yml` to change the host ports:
```yaml
ports:
  - "8001:8000"  # Change 8001 to any free port
```

---

## Security Notes

- All passwords in `.env.example` are placeholders — **change every one** before use
- JWT tokens expire after 30 minutes; refresh tokens after 7 days
- Documents are stored with per-user isolation — users only see their own documents
- All file uploads are validated for type and size before processing
- No document content is sent to external APIs without user upload
- TLS/HTTPS should be configured via a reverse proxy (nginx/Cloudflare) in staging and production

---

## Phase 2 Preview

Phase 2 will add:
- Role-Based Access Control (Admin, Manager, Viewer)
- Contract Intelligence Module
- Policy Compliance Navigator
- Google Drive integration
- DOCX/PDF export of answers
- Multi-tenant organisation support

---

## Support

For issues during development, check:
1. Container logs: `docker compose logs [service] --follow`
2. API docs: http://localhost:8000/api/docs
3. The `docs/PHASE1_TECHNICAL.md` for architecture details

---

*Document Intelligence RAG Platform · Phase 1 MVP · Version 0.1.0 · Confidential*
