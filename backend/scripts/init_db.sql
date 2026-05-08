-- ============================================================
-- Document Intelligence RAG Platform — Database Initialisation
-- ============================================================
-- Run automatically by Docker on first start.
-- Enables the pgvector extension required for semantic search.
-- ============================================================

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pg_trgm for text search
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Confirm setup
SELECT 'pgvector extension enabled: ' || extversion AS status
FROM pg_extension WHERE extname = 'vector';
