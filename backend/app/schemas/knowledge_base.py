"""Knowledge-base inventory, status, and data-quality schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DocumentRecord(BaseModel):
    filename: str
    document_title: str
    document_code: str
    effective_date: str
    issuing_authority: str = ""
    classification: str = ""
    page_count: int
    document_category: str
    sha256: str
    processing_status: str
    raw_sections_count: int = 0
    canonical_chunks_count: int = 0
    duplicate_chunks_count: int = 0
    tables_extracted: int = 0
    missing_toc_sections: list[str] = Field(default_factory=list)
    anomaly_count: int = 0
    currency_glyph_replacements: int = 0


class KnowledgeBaseStatus(BaseModel):
    ready: bool
    collection_name: str
    embedding_model: str
    embedding_dimension: int | None = None
    chunk_strategy_version: str
    chunk_size_tokens: int
    chunk_overlap_tokens: int
    documents_count: int
    total_pages: int
    indexed_canonical_chunks: int
    total_extracted_units: int = 0
    duplicate_units_detected: int = 0
    duplicate_clusters_count: int = 0
    flagged_anomalies_count: int = 0
    last_ingested_at: str | None = None


class IngestionRunResponse(BaseModel):
    status: str
    duration_seconds: float
    documents_processed: int
    indexed_chunks: int
    duplicate_units_detected: int
    flagged_anomalies_count: int
    collection_name: str
    embedding_model: str
    warnings: list[str] = Field(default_factory=list)


class QualityReportResponse(BaseModel):
    generated_at: str | None = None
    currency_normalization_summary: dict[str, int] = Field(default_factory=dict)
    duplicate_summary: dict[str, Any] = Field(default_factory=dict)
    anomalies: list[dict[str, Any]] = Field(default_factory=list)
    missing_toc_sections: dict[str, list[str]] = Field(default_factory=dict)
