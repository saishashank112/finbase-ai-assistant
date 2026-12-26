"""Persistent ChromaDB vector store with idempotent upserts and model-version guards."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.exceptions import EmbeddingMismatchError, VectorStoreError
from app.core.logging import get_logger

logger = get_logger(__name__)


def _encode_meta(chunk: dict[str, Any]) -> dict[str, Any]:
    """Flatten chunk metadata into Chroma-safe scalar values."""
    return {
        "source_filename": str(chunk["source_filename"]),
        "document_title": str(chunk["document_title"]),
        "document_code": str(chunk["document_code"]),
        "document_category": str(chunk["document_category"]),
        "effective_date": str(chunk.get("effective_date", "Unknown")),
        "section_number": str(chunk["section_number"]),
        "section_title": str(chunk["section_title"]),
        "page_number": int(chunk["page_number"]),
        "page_end": int(chunk.get("page_end", chunk["page_number"])),
        "content_role": str(chunk.get("content_role", "core_policy")),
        "is_table": bool(chunk.get("is_table", False)),
        "is_canonical": bool(chunk.get("is_canonical", True)),
        "duplicate_group_id": str(chunk.get("duplicate_group_id", "")),
        "duplicate_count": int(chunk.get("duplicate_count", 1)),
        "content_hash": str(chunk.get("content_hash", "")),
        "token_count": int(chunk.get("token_count", 0)),
        "data_quality_flags_json": json.dumps(chunk.get("data_quality_flags", [])),
        "data_quality_notes_json": json.dumps(chunk.get("data_quality_notes", [])),
        "raw_text": str(chunk.get("text", "")),
    }


def _decode_hit(chunk_id: str, doc_text: str, meta: dict[str, Any], distance: float) -> dict[str, Any]:
    # Chroma cosine distance = 1 - cosine_similarity (range [0, 2])
    similarity = max(0.0, min(1.0, 1.0 - float(distance)))
    return {
        "chunk_id": chunk_id,
        "text": meta.get("raw_text") or doc_text,
        "embedding_text": doc_text,
        "source_filename": meta.get("source_filename", ""),
        "document_title": meta.get("document_title", ""),
        "document_code": meta.get("document_code", ""),
        "document_category": meta.get("document_category", ""),
        "effective_date": meta.get("effective_date", ""),
        "section_number": meta.get("section_number", ""),
        "section_title": meta.get("section_title", ""),
        "page_number": int(meta.get("page_number", 0)),
        "page_end": int(meta.get("page_end", meta.get("page_number", 0))),
        "content_role": meta.get("content_role", "core_policy"),
        "is_table": bool(meta.get("is_table", False)),
        "is_canonical": bool(meta.get("is_canonical", True)),
        "duplicate_group_id": meta.get("duplicate_group_id", ""),
        "duplicate_count": int(meta.get("duplicate_count", 1)),
        "data_quality_flags": json.loads(meta.get("data_quality_flags_json") or "[]"),
        "data_quality_notes": json.loads(meta.get("data_quality_notes_json") or "[]"),
        "dense_score": round(similarity, 4),
        "relevance_score": round(similarity, 4),
        "retrieval_method": "dense",
    }


class ChromaVectorStore:
    """Manages a persistent cosine-similarity ChromaDB collection with strict model checking."""

    def __init__(
        self,
        *,
        persist_dir: Path,
        collection_name: str,
        embedding_model: str,
        embedding_dimension: int | None = None,
        chunk_strategy_version: str = "structure-v1",
        chunk_size_tokens: int = 600,
        chunk_overlap_tokens: int = 90,
    ):
        self.persist_dir = persist_dir
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.embedding_dimension = embedding_dimension
        self.chunk_strategy_version = chunk_strategy_version
        self.chunk_size_tokens = chunk_size_tokens
        self.chunk_overlap_tokens = chunk_overlap_tokens
        self._collection = None

        try:
            self._client = chromadb.PersistentClient(
                path=str(self.persist_dir),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        except Exception as exc:
            raise VectorStoreError(f"Failed to initialize ChromaDB at {self.persist_dir}: {exc}") from exc

    def _expected_metadata(self) -> dict[str, Any]:
        meta: dict[str, Any] = {
            "hnsw:space": "cosine",
            "embedding_model": self.embedding_model,
            "chunk_strategy_version": self.chunk_strategy_version,
            "chunk_size_tokens": int(self.chunk_size_tokens),
            "chunk_overlap_tokens": int(self.chunk_overlap_tokens),
        }
        if self.embedding_dimension is not None:
            meta["embedding_dimension"] = int(self.embedding_dimension)
        return meta

    def get_collection(self, *, allow_mismatch: bool = False):
        if self._collection is not None and not allow_mismatch:
            return self._collection
        try:
            col = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata=self._expected_metadata(),
            )
        except Exception as exc:
            raise VectorStoreError(f"Unable to open collection '{self.collection_name}': {exc}") from exc

        existing_meta = col.metadata or {}
        existing_model = existing_meta.get("embedding_model")
        existing_dim = existing_meta.get("embedding_dimension")

        if not allow_mismatch and col.count() > 0:
            if existing_model and existing_model != self.embedding_model:
                raise EmbeddingMismatchError(
                    f"Chroma collection '{self.collection_name}' was indexed with '{existing_model}', "
                    f"but configured model is '{self.embedding_model}'. Re-index with --force-reindex."
                )
            if (
                self.embedding_dimension is not None
                and existing_dim is not None
                and int(existing_dim) != int(self.embedding_dimension)
            ):
                raise EmbeddingMismatchError(
                    f"Chroma collection dimension mismatch: stored={existing_dim}, "
                    f"configured={self.embedding_dimension}. Re-index with --force-reindex."
                )
        self._collection = col
        return col

    def get_collection_metadata(self) -> dict[str, Any]:
        try:
            col = self._client.get_collection(name=self.collection_name)
            return {"count": col.count(), "metadata": col.metadata or {}}
        except Exception:
            return {"count": 0, "metadata": {}}

    def count(self) -> int:
        try:
            col = self._client.get_collection(name=self.collection_name)
            return int(col.count())
        except Exception:
            return 0

    def upsert_batch(
        self,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
        *,
        collection=None,
    ) -> int:
        """Upsert a pre-filtered batch without running global stale-ID pruning."""
        if not chunks:
            return 0
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have identical lengths.")
        col = collection if collection is not None else self.get_collection()
        col.upsert(
            ids=[ch["chunk_id"] for ch in chunks],
            documents=[ch["embedding_text"] for ch in chunks],
            embeddings=embeddings,
            metadatas=[_encode_meta(ch) for ch in chunks],
        )
        return len(chunks)

    def upsert_chunks(
        self,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
        *,
        force_reindex: bool = False,
        batch_size: int = 32,
    ) -> dict[str, int]:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have identical lengths.")

        if force_reindex:
            try:
                self._client.delete_collection(name=self.collection_name)
                self._collection = None
                logger.info("Deleted existing collection '%s' for forced re-index.", self.collection_name)
            except Exception:
                pass

        col = self.get_collection(allow_mismatch=force_reindex)

        # Fetch existing IDs + content hashes for idempotent duplicate-free upserts
        existing_hashes: dict[str, str] = {}
        if col.count() > 0:
            existing = col.get(include=["metadatas"])
            for cid, meta in zip(existing.get("ids", []), existing.get("metadatas", []), strict=False):
                existing_hashes[cid] = (meta or {}).get("content_hash", "")

        incoming_ids = {ch["chunk_id"] for ch in chunks}
        stale_ids = [cid for cid in existing_hashes if cid not in incoming_ids]
        if stale_ids:
            col.delete(ids=stale_ids)

        to_upsert_idx = [
            i
            for i, ch in enumerate(chunks)
            if existing_hashes.get(ch["chunk_id"]) != ch.get("content_hash")
        ]
        skipped = len(chunks) - len(to_upsert_idx)

        for start in range(0, len(to_upsert_idx), batch_size):
            batch_indices = to_upsert_idx[start : start + batch_size]
            col.upsert(
                ids=[chunks[i]["chunk_id"] for i in batch_indices],
                documents=[chunks[i]["embedding_text"] for i in batch_indices],
                embeddings=[embeddings[i] for i in batch_indices],
                metadatas=[_encode_meta(chunks[i]) for i in batch_indices],
            )

        return {
            "upserted": len(to_upsert_idx),
            "skipped_unchanged": skipped,
            "removed_stale": len(stale_ids),
            "total_in_collection": int(col.count()),
        }

    def query(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 10,
        category_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        col = self.get_collection()
        total = col.count()
        if total == 0:
            return []

        where_filter: dict[str, Any] | None = None
        if category_filter:
            where_filter = {"document_category": category_filter}

        try:
            res = col.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, total),
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            raise VectorStoreError(f"Vector similarity query failed: {exc}") from exc

        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        return [
            _decode_hit(cid, doc, meta or {}, dist)
            for cid, doc, meta, dist in zip(ids, docs, metas, dists, strict=False)
        ]

    def get_all_chunks(self) -> list[dict[str, Any]]:
        """Return all stored chunks for BM25 index initialization."""
        try:
            col = self._client.get_collection(name=self.collection_name)
        except Exception:
            return []
        total = int(col.count())
        if total == 0:
            return []
        # Page reads in modest batches so Chroma does not materialize oversized payloads at once.
        out: list[dict[str, Any]] = []
        batch_size = 64
        for offset in range(0, total, batch_size):
            data = col.get(include=["documents", "metadatas"], limit=batch_size, offset=offset)
            for cid, doc, meta in zip(
                data.get("ids", []),
                data.get("documents", []),
                data.get("metadatas", []),
                strict=False,
            ):
                hit = _decode_hit(cid, doc, meta or {}, 1.0)
                hit["dense_score"] = 0.0
                hit["relevance_score"] = 0.0
                out.append(hit)
        return out
