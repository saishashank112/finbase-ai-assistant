"""End-to-end document ingestion, cleaning, deduplication, chunking, and indexing pipeline."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from typing import Any

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.memory import log_memory, release_unused_memory
from app.embeddings.service import EmbeddingService
from app.ingestion.chunkers.structure_chunker import chunk_units
from app.ingestion.cleaners.text_cleaner import cluster_duplicates, detect_unit_anomalies
from app.ingestion.loaders.document_loader import discover_documents
from app.ingestion.parsers.pdf_parser import ParsedDocument, parse_docx, parse_pdf
from app.vectorstore.chroma_store import ChromaVectorStore

logger = get_logger(__name__)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def run_document_processing(settings: Settings) -> dict[str, Any]:
    """Run stages 1–10 (discover, parse, clean, flag anomalies, dedup, chunk) and write reports."""
    docs_dir = settings.documents_path
    proc_dir = settings.processed_path
    raw_dir = proc_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    discovered = discover_documents(docs_dir)
    if not discovered:
        raise FileNotFoundError(f"No supported PDF/DOCX documents found in {docs_dir}")

    inventory: list[dict[str, Any]] = []
    all_units: list[dict[str, Any]] = []
    all_anomalies: list[dict[str, Any]] = []
    all_clusters: list[dict[str, Any]] = []
    currency_summary: dict[str, int] = {}
    missing_toc_map: dict[str, list[str]] = {}
    warnings: list[str] = []

    for item in discovered:
        logger.info("Parsing %s (%s)...", item.filename, item.document_category)
        if item.extension == ".pdf":
            parsed: ParsedDocument = parse_pdf(item.path, item.document_category)
        else:
            parsed = parse_docx(item.path, item.document_category)

        # Save raw extracted text snapshot for full auditability
        (raw_dir / f"{item.path.stem}.raw.json").write_text(
            json.dumps(
                {
                    "filename": parsed.filename,
                    "document_code": parsed.document_code,
                    "page_count": parsed.page_count,
                    "raw_pages": parsed.raw_pages,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        # Detect anomalies per unit BEFORE deduplication so canonical inherits flags
        doc_anomalies: list[dict[str, Any]] = []
        for unit in parsed.units:
            if unit.get("content_role") == "toc":
                unit["anomalies"] = []
                continue
            unit_flags = detect_unit_anomalies(
                filename=unit["source_filename"],
                document_code=unit["document_code"],
                section_number=str(unit["section_number"]),
                page_number=int(unit["page_number"]),
                text=unit["cleaned_text"],
            )
            unit["anomalies"] = unit_flags
            doc_anomalies.extend(unit_flags)

        # Cluster duplicates within this document (transparent, zero silent deletion)
        deduped_units, clusters = cluster_duplicates(parsed.units)
        all_units.extend(deduped_units)
        all_clusters.extend(clusters)

        # Keep unique anomalies per (filename, code) for repeated ops boilerplate; per section otherwise
        seen_anom: set[tuple[str, str, str]] = set()
        for u in deduped_units:
            for a in u.get("anomalies", []):
                sec_key = (
                    "*"
                    if u.get("content_role", "").startswith("ops_standard")
                    else str(a["section_number"])
                )
                sig = (a["source_filename"], a["code"], sec_key)
                if sig not in seen_anom:
                    seen_anom.add(sig)
                    all_anomalies.append(a)

        doc_chunks = chunk_units(
            deduped_units,
            chunk_size_tokens=settings.chunk_size_tokens,
            chunk_overlap_tokens=settings.chunk_overlap_tokens,
            include_duplicates=False,
        )
        canonical_units = sum(
            1 for u in deduped_units if u.get("content_role") != "toc" and u.get("is_canonical")
        )
        dup_units = sum(
            1 for u in deduped_units if u.get("content_role") != "toc" and not u.get("is_canonical")
        )

        currency_summary[parsed.filename] = parsed.currency_replacements
        if parsed.missing_toc_sections:
            missing_toc_map[parsed.filename] = parsed.missing_toc_sections
            warnings.append(
                f"{parsed.filename}: ToC references missing body sections: "
                f"{', '.join(parsed.missing_toc_sections)}"
            )

        inventory.append(
            {
                "filename": parsed.filename,
                "document_title": parsed.document_title,
                "document_code": parsed.document_code,
                "effective_date": parsed.effective_date,
                "issuing_authority": parsed.issuing_authority,
                "classification": parsed.classification,
                "page_count": parsed.page_count,
                "document_category": parsed.document_category,
                "sha256": item.sha256,
                "processing_status": "processed",
                "raw_sections_count": len([u for u in deduped_units if u.get("content_role") != "toc"]),
                "canonical_chunks_count": len(doc_chunks),
                "canonical_units_count": canonical_units,
                "duplicate_chunks_count": dup_units,
                "tables_extracted": parsed.tables_count,
                "missing_toc_sections": parsed.missing_toc_sections,
                "anomaly_count": len(
                    [a for a in all_anomalies if a["source_filename"] == parsed.filename]
                ),
                "currency_glyph_replacements": parsed.currency_replacements,
            }
        )
        # Release per-document parsed buffers before moving to the next PDF.
        del parsed, doc_anomalies, deduped_units, clusters, doc_chunks
        release_unused_memory()

    canonical_chunks = chunk_units(
        all_units,
        chunk_size_tokens=settings.chunk_size_tokens,
        chunk_overlap_tokens=settings.chunk_overlap_tokens,
        include_duplicates=False,
    )

    generated_at = _utc_now()

    # Write JSONL chunks for BM25 loading, inspection, and reproducible testing
    chunks_path = proc_dir / "chunks.jsonl"
    with chunks_path.open("w", encoding="utf-8") as fh:
        for ch in canonical_chunks:
            fh.write(json.dumps(ch, ensure_ascii=False) + "\n")

    # Write audit reports
    duplicate_report = {
        "generated_at": generated_at,
        "total_extracted_units": len([u for u in all_units if u.get("content_role") != "toc"]),
        "canonical_units": sum(
            1 for u in all_units if u.get("content_role") != "toc" and u.get("is_canonical")
        ),
        "duplicate_units_detected": sum(
            1 for u in all_units if u.get("content_role") != "toc" and not u.get("is_canonical")
        ),
        "duplicate_clusters_count": len(all_clusters),
        "clusters": all_clusters,
    }
    quality_report = {
        "generated_at": generated_at,
        "currency_normalization_summary": currency_summary,
        "duplicate_summary": {
            "total_extracted_units": duplicate_report["total_extracted_units"],
            "canonical_units": duplicate_report["canonical_units"],
            "duplicate_units_detected": duplicate_report["duplicate_units_detected"],
            "duplicate_clusters_count": duplicate_report["duplicate_clusters_count"],
        },
        "anomalies": all_anomalies,
        "missing_toc_sections": missing_toc_map,
    }

    (proc_dir / "inventory.json").write_text(
        json.dumps({"generated_at": generated_at, "documents": inventory}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (proc_dir / "duplicate_report.json").write_text(
        json.dumps(duplicate_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (proc_dir / "data_quality_report.json").write_text(
        json.dumps(quality_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "generated_at": generated_at,
        "inventory": inventory,
        "chunks": canonical_chunks,
        "duplicate_report": duplicate_report,
        "quality_report": quality_report,
        "warnings": warnings,
    }


def run_full_ingestion(
    settings: Settings,
    *,
    embedding_service: EmbeddingService | None = None,
    vector_store: ChromaVectorStore | None = None,
    force_reindex: bool = False,
) -> dict[str, Any]:
    """Execute complete ingestion pipeline including embeddings & idempotent ChromaDB upsert."""
    started = time.perf_counter()
    processed = run_document_processing(settings)
    chunks = processed["chunks"]

    emb = embedding_service or EmbeddingService(
        model_name=settings.embedding_model,
        batch_size=settings.embedding_batch_size,
    )
    store = vector_store or ChromaVectorStore(
        persist_dir=settings.chroma_path,
        collection_name=settings.chroma_collection_name,
        embedding_model=settings.embedding_model,
        embedding_dimension=emb.dimension,
        chunk_strategy_version=settings.chunk_strategy_version,
        chunk_size_tokens=settings.chunk_size_tokens,
        chunk_overlap_tokens=settings.chunk_overlap_tokens,
    )

    # Embed & upsert in small batches so all chunk vectors are never buffered together.
    log_memory("ingestion_before_embedding")
    if force_reindex:
        store.upsert_chunks([], [], force_reindex=True)
    batch_sz = max(1, min(int(settings.embedding_batch_size), 16))
    upserted_total = 0
    skipped_total = 0
    removed_stale_total = 0

    col = store.get_collection(allow_mismatch=force_reindex)
    existing_hashes: dict[str, str] = {}
    if col.count() > 0:
        existing = col.get(include=["metadatas"])
        for cid, meta in zip(existing.get("ids", []), existing.get("metadatas", []), strict=False):
            existing_hashes[cid] = (meta or {}).get("content_hash", "")
    incoming_ids = {ch["chunk_id"] for ch in chunks}
    stale_ids = [cid for cid in existing_hashes if cid not in incoming_ids]
    if stale_ids:
        col.delete(ids=stale_ids)
        removed_stale_total = len(stale_ids)

    changed_chunks = [
        ch for ch in chunks if existing_hashes.get(ch["chunk_id"]) != ch.get("content_hash")
    ]
    skipped_total = len(chunks) - len(changed_chunks)

    for start in range(0, len(changed_chunks), batch_sz):
        batch_chunks = changed_chunks[start : start + batch_sz]
        batch_vectors = emb.embed_documents([ch["embedding_text"] for ch in batch_chunks])
        upserted_total += store.upsert_batch(batch_chunks, batch_vectors, collection=col)
        del batch_chunks, batch_vectors
        release_unused_memory()

    upsert_stats = {
        "upserted": upserted_total,
        "skipped_unchanged": skipped_total,
        "removed_stale": removed_stale_total,
        "total_in_collection": int(store.count()),
    }
    log_memory("ingestion_after_embedding")

    duration = round(time.perf_counter() - started, 2)
    report = {
        "status": "completed",
        "generated_at": processed["generated_at"],
        "duration_seconds": duration,
        "documents_processed": len(processed["inventory"]),
        "indexed_chunks": upsert_stats["total_in_collection"],
        "upserted_chunks": upsert_stats["upserted"],
        "skipped_unchanged": upsert_stats["skipped_unchanged"],
        "removed_stale": upsert_stats["removed_stale"],
        "duplicate_units_detected": processed["duplicate_report"]["duplicate_units_detected"],
        "duplicate_clusters_count": processed["duplicate_report"]["duplicate_clusters_count"],
        "flagged_anomalies_count": len(processed["quality_report"]["anomalies"]),
        "collection_name": settings.chroma_collection_name,
        "embedding_model": settings.embedding_model,
        "embedding_dimension": emb.dimension,
        "chunk_size_tokens": settings.chunk_size_tokens,
        "chunk_overlap_tokens": settings.chunk_overlap_tokens,
        "warnings": processed["warnings"],
    }
    (settings.processed_path / "ingestion_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info(
        "Ingestion completed in %.2fs: %d docs, %d chunks indexed (%d upserted, %d unchanged), %d duplicates clustered.",
        duration,
        report["documents_processed"],
        report["indexed_chunks"],
        report["upserted_chunks"],
        report["skipped_unchanged"],
        report["duplicate_units_detected"],
    )
    return report
