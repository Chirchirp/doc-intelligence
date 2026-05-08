"""
Document Intelligence RAG Platform — Application Configuration
Phase 1 MVP | Core Settings
"""
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, field_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Application ─────────────────────────────────────────
    APP_NAME: str = "Document Intelligence RAG Platform"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    SECRET_KEY: str

    # ─── Database ────────────────────────────────────────────
    DATABASE_URL: str
    POSTGRES_DB: str = "docintelligence"
    POSTGRES_USER: str = "docuser"
    POSTGRES_PASSWORD: str

    # ─── Redis ───────────────────────────────────────────────
    REDIS_URL: str

    # ─── File Storage ────────────────────────────────────────
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_ROOT_USER: str
    MINIO_ROOT_PASSWORD: str
    MINIO_BUCKET_NAME: str = "doc-intelligence"
    MINIO_USE_SSL: bool = False

    # ─── AI APIs ─────────────────────────────────────────────
    GROQ_API_KEY: str
    OPENAI_API_KEY: str                          # Still used for embeddings
    LLM_MODEL: str = "llama-3.3-70b-versatile"  # Groq model
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSIONS: int = 1536

    # ─── JWT ─────────────────────────────────────────────────
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ─── CORS ────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # ─── RAG ─────────────────────────────────────────────────
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5
    MAX_CONTEXT_TOKENS: int = 8000

    # ─── Security ────────────────────────────────────────────
    BCRYPT_ROUNDS: int = 12
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_FILE_TYPES: List[str] = ["pdf", "docx", "txt", "doc"]
    RATE_LIMIT_PER_MINUTE: int = 60

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()