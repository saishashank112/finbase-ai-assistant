"""Centralized application configuration with strict validation."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Typed environment-backed configuration for the FinBase RAG service."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_name: str = "FinBase AI Assistant"
    app_version: str = "1.0.0"
    log_level: str = "INFO"
    debug: bool = False

    # Server & Security
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    admin_api_key: str = ""
    rate_limit_per_minute: int = Field(default=30, ge=1, le=600)
    max_query_length: int = Field(default=2000, ge=10, le=10000)
    max_request_body_bytes: int = Field(default=65536, ge=1024, le=1048576)

    # LLM Provider
    llm_provider: Literal["gemini", "openai"] = "gemini"
    llm_temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    llm_max_output_tokens: int = Field(default=1024, ge=64, le=4096)
    llm_timeout_seconds: float = Field(default=45.0, ge=5.0, le=180.0)
    llm_max_retries: int = Field(default=2, ge=0, le=5)

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Embeddings
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_batch_size: int = Field(default=32, ge=1, le=256)

    # Chunking
    chunk_strategy_version: str = "structure-v1"
    chunk_size_tokens: int = Field(default=600, ge=150, le=1500)
    chunk_overlap_tokens: int = Field(default=90, ge=0, le=400)

    # Retrieval
    retrieval_strategy: Literal["dense", "bm25", "hybrid"] = "hybrid"
    retrieval_top_k: int = Field(default=6, ge=1, le=20)
    retrieval_candidate_k: int = Field(default=18, ge=4, le=60)
    rrf_k: int = Field(default=60, ge=1, le=200)
    min_relevance_score: float = Field(default=0.35, ge=0.0, le=1.0)
    use_reranker: bool = False
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    max_context_tokens: int = Field(default=3600, ge=500, le=16000)

    # Conversation Memory
    max_history_turns: int = Field(default=6, ge=0, le=20)
    enable_query_rewrite: bool = True

    # Storage paths
    documents_dir: str = "./data/documents"
    processed_dir: str = "./data/processed"
    evaluation_dir: str = "./data/evaluation"
    chroma_persist_dir: str = "./storage/chroma"
    chroma_collection_name: str = "finbase_knowledge_base"
    sqlite_db_path: str = "./storage/finbase.db"

    auto_ingest_if_empty: bool = False

    @field_validator("chunk_overlap_tokens")
    @classmethod
    def validate_overlap(cls, value: int, info) -> int:
        chunk_size = info.data.get("chunk_size_tokens", 600)
        if value >= chunk_size:
            raise ValueError("chunk_overlap_tokens must be smaller than chunk_size_tokens")
        return value

    def resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        return path if path.is_absolute() else (BACKEND_ROOT / path).resolve()

    @property
    def documents_path(self) -> Path:
        return self.resolve_path(self.documents_dir)

    @property
    def processed_path(self) -> Path:
        return self.resolve_path(self.processed_dir)

    @property
    def evaluation_path(self) -> Path:
        return self.resolve_path(self.evaluation_dir)

    @property
    def chroma_path(self) -> Path:
        return self.resolve_path(self.chroma_persist_dir)

    @property
    def sqlite_path(self) -> Path:
        return self.resolve_path(self.sqlite_db_path)

    @property
    def cors_origin_list(self) -> list[str]:
        origins: list[str] = []
        for item in self.cors_origins.split(","):
            cleaned = item.strip().rstrip("/")
            if not cleaned or cleaned == "*":
                continue
            origins.append(cleaned)
        return origins or ["http://localhost:5173"]

    @property
    def active_llm_model(self) -> str:
        return self.gemini_model if self.llm_provider == "gemini" else self.openai_model

    @property
    def active_llm_api_key(self) -> str:
        return self.gemini_api_key if self.llm_provider == "gemini" else self.openai_api_key

    @property
    def is_llm_configured(self) -> bool:
        key = self.active_llm_api_key.strip()
        return bool(key) and not key.startswith("your-")

    def config_warnings(self) -> list[str]:
        warnings: list[str] = []
        if not self.is_llm_configured:
            env_var = "GEMINI_API_KEY" if self.llm_provider == "gemini" else "OPENAI_API_KEY"
            warnings.append(
                f"LLM provider '{self.llm_provider}' is selected but {env_var} is not configured. "
                "Chat generation requires a valid API key in backend/.env."
            )
        if "*" in [item.strip() for item in self.cors_origins.split(",")]:
            warnings.append(
                "CORS_ORIGINS cannot contain '*' when allow_credentials=True; wildcard was ignored."
            )
        if not self.admin_api_key or self.admin_api_key == "change-me-to-a-strong-random-secret":
            if self.app_env == "production":
                warnings.append("ADMIN_API_KEY is missing or uses the default placeholder.")
            else:
                warnings.append(
                    "ADMIN_API_KEY is not set; administrative endpoints will deny all requests."
                )
        return warnings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
