"""Knowledge-base inventory, status, quality audit, and admin ingestion endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.api.dependencies.services import ServiceContainer, get_container, require_admin
from app.core.exceptions import ResourceNotFoundError
from app.schemas.knowledge_base import (
    DocumentRecord,
    IngestionRunResponse,
    KnowledgeBaseStatus,
    QualityReportResponse,
)

router = APIRouter(tags=["Knowledge Base"])


def _read_json(path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/knowledge-base/documents", response_model=list[DocumentRecord])
def list_documents(container: ServiceContainer = Depends(get_container)) -> list[DocumentRecord]:
    inv = _read_json(container.settings.processed_path / "inventory.json")
    docs = inv.get("documents", [])
    return [DocumentRecord(**doc) for doc in docs]


@router.get("/knowledge-base/documents/{filename}/download")
def download_document(
    filename: str,
    inline: bool = Query(default=False),
    container: ServiceContainer = Depends(get_container),
) -> FileResponse:
    """Safely serve one of the ingested official PDFs with path-traversal protection."""
    inv = _read_json(container.settings.processed_path / "inventory.json")
    allowed = {d["filename"] for d in inv.get("documents", [])}
    if filename not in allowed:
        raise ResourceNotFoundError(f"Document '{filename}' not found in knowledge base.")
    docs_dir = container.settings.documents_path.resolve()
    target = (docs_dir / filename).resolve()
    if target.parent != docs_dir or not target.is_file():
        raise ResourceNotFoundError(f"Document '{filename}' is unavailable.")
    disposition = "inline" if inline else "attachment"
    return FileResponse(
        path=str(target),
        media_type="application/pdf",
        filename=filename,
        headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
    )


@router.get("/knowledge-base/status", response_model=KnowledgeBaseStatus)
def get_kb_status(container: ServiceContainer = Depends(get_container)) -> KnowledgeBaseStatus:
    cfg = container.settings
    inv = _read_json(cfg.processed_path / "inventory.json")
    ing = _read_json(cfg.processed_path / "ingestion_report.json")
    dup = _read_json(cfg.processed_path / "duplicate_report.json")
    qual = _read_json(cfg.processed_path / "data_quality_report.json")
    col_info = container.vector_store.get_collection_metadata()
    docs = inv.get("documents", [])

    return KnowledgeBaseStatus(
        ready=col_info["count"] > 0,
        collection_name=cfg.chroma_collection_name,
        embedding_model=col_info["metadata"].get("embedding_model", cfg.embedding_model),
        embedding_dimension=col_info["metadata"].get("embedding_dimension"),
        chunk_strategy_version=col_info["metadata"].get(
            "chunk_strategy_version", cfg.chunk_strategy_version
        ),
        chunk_size_tokens=int(col_info["metadata"].get("chunk_size_tokens", cfg.chunk_size_tokens)),
        chunk_overlap_tokens=int(
            col_info["metadata"].get("chunk_overlap_tokens", cfg.chunk_overlap_tokens)
        ),
        documents_count=len(docs),
        total_pages=sum(int(d.get("page_count", 0)) for d in docs),
        indexed_canonical_chunks=col_info["count"],
        total_extracted_units=int(dup.get("total_extracted_units", 0)),
        duplicate_units_detected=int(dup.get("duplicate_units_detected", 0)),
        duplicate_clusters_count=int(dup.get("duplicate_clusters_count", 0)),
        flagged_anomalies_count=len(qual.get("anomalies", [])),
        last_ingested_at=ing.get("generated_at"),
    )


@router.get("/knowledge-base/quality-report", response_model=QualityReportResponse)
def get_quality_report(container: ServiceContainer = Depends(get_container)) -> QualityReportResponse:
    qual = _read_json(container.settings.processed_path / "data_quality_report.json")
    return QualityReportResponse(
        generated_at=qual.get("generated_at"),
        currency_normalization_summary=qual.get("currency_normalization_summary", {}),
        duplicate_summary=qual.get("duplicate_summary", {}),
        anomalies=qual.get("anomalies", []),
        missing_toc_sections=qual.get("missing_toc_sections", {}),
    )


@router.post(
    "/admin/ingestion/run",
    response_model=IngestionRunResponse,
    dependencies=[Depends(require_admin)],
    tags=["Admin"],
)
def trigger_ingestion(
    force_reindex: bool = False,
    container: ServiceContainer = Depends(get_container),
) -> IngestionRunResponse:
    # Lazily import PDF parsing libraries so ordinary web workers avoid their startup RSS.
    from app.ingestion.pipeline import run_full_ingestion

    report = run_full_ingestion(
        container.settings,
        embedding_service=container.embedding_service,
        vector_store=container.vector_store,
        force_reindex=force_reindex,
    )
    container.retrieval_service.refresh_bm25()
    return IngestionRunResponse(
        status=report["status"],
        duration_seconds=report["duration_seconds"],
        documents_processed=report["documents_processed"],
        indexed_chunks=report["indexed_chunks"],
        duplicate_units_detected=report["duplicate_units_detected"],
        flagged_anomalies_count=report["flagged_anomalies_count"],
        collection_name=report["collection_name"],
        embedding_model=report["embedding_model"],
        warnings=report["warnings"],
    )
