"""Shared common API schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    version: str
    environment: str
    llm_provider: str
    llm_model: str
    llm_configured: bool
    embedding_model: str
    retrieval_strategy: str
    use_reranker: bool
    vector_store_ready: bool
    indexed_chunks: int
    warnings: list[str] = Field(default_factory=list)


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
