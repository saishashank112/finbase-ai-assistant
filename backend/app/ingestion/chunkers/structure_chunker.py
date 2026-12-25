"""Structure-aware chunking module preserving section, table, and FAQ boundaries."""

from __future__ import annotations

import re
from typing import Any

from app.utils.tokens import count_tokens, sha256_text

_PARA_SPLIT_RE = re.compile(r"\n{2,}|\n(?=[•\-]\s)")


def _split_oversized_text(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    """Split a long section cleanly on paragraph/bullet/sentence boundaries with token overlap."""
    if count_tokens(text) <= max_tokens:
        return [text]

    segments = [seg.strip() for seg in _PARA_SPLIT_RE.split(text) if seg.strip()]
    if len(segments) == 1:
        segments = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for seg in segments:
        seg_tokens = count_tokens(seg)
        if current and current_tokens + seg_tokens > max_tokens:
            chunks.append("\n".join(current).strip())
            # Build tail overlap
            overlap: list[str] = []
            ov_tokens = 0
            for prev in reversed(current):
                p_tok = count_tokens(prev)
                if ov_tokens + p_tok > overlap_tokens and overlap:
                    break
                overlap.insert(0, prev)
                ov_tokens += p_tok
            current = overlap
            current_tokens = ov_tokens

        # Hard-slice single ultra-long segment safely by words
        if seg_tokens > max_tokens:
            words = seg.split()
            step = max(50, int(max_tokens * 0.7))
            ov_w = max(0, int(overlap_tokens * 0.7))
            start = 0
            while start < len(words):
                end = min(len(words), start + step)
                chunks.append(" ".join(words[start:end]))
                if end == len(words):
                    break
                start = max(end - ov_w, start + 1)
            current = []
            current_tokens = 0
            continue

        current.append(seg)
        current_tokens += seg_tokens

    if current:
        chunks.append("\n".join(current).strip())
    return chunks


def _contextual_header(unit: dict[str, Any]) -> str:
    return (
        f"[Document: {unit['document_title']} ({unit['document_code']}) | "
        f"Category: {unit['document_category']} | "
        f"Section {unit['section_number']}: {unit['section_title']} | "
        f"Page {unit['page_number']}]"
    )


def chunk_units(
    units: list[dict[str, Any]],
    *,
    chunk_size_tokens: int = 600,
    chunk_overlap_tokens: int = 90,
    include_duplicates: bool = False,
) -> list[dict[str, Any]]:
    """Convert parsed, deduplicated document units into metadata-rich retrieval chunks.

    - Tables and individual FAQ entries remain atomic when within token budget.
    - Pure ToC entries are excluded from retrieval chunks.
    - When `include_duplicates=False` (default), only canonical representatives are indexed,
      while `duplicate_count` & `duplicate_locations` are preserved on the canonical chunk.
    """
    chunks: list[dict[str, Any]] = []

    for unit in units:
        role = unit.get("content_role", "core_policy")
        if role == "toc":
            continue
        if not include_duplicates and not unit.get("is_canonical", True):
            continue

        text = unit.get("cleaned_text", "").strip()
        if not text:
            continue
        # Skip bare section heading-only stubs (e.g. "Section 23: FAQ Directory (Items 1 - 100)")
        if (
            not unit.get("is_table")
            and "\n" not in text
            and text.lower().startswith("section ")
            and "faq directory" in text.lower()
        ):
            continue

        header = _contextual_header(unit)
        header_tokens = count_tokens(header)
        body_budget = max(120, chunk_size_tokens - header_tokens)

        # Tables & FAQs kept atomic up to 1.4x budget so financial rows aren't severed
        if unit.get("is_table") or role.startswith("faq"):
            effective_budget = int(body_budget * 1.45)
        else:
            effective_budget = body_budget

        pieces = _split_oversized_text(text, effective_budget, chunk_overlap_tokens)
        anomaly_flags = unit.get("anomalies", [])
        flag_codes = [a["code"] for a in anomaly_flags]
        flag_notes = [a["description"] for a in anomaly_flags]

        for idx, piece in enumerate(pieces):
            full_text = f"{header}\n{piece}"
            chunk_id = (
                f"{unit['document_code']}__S{unit['section_number']}__"
                f"P{unit['page_number']}__{unit['unit_id'].split('-')[-1]}_C{idx}"
            )
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "content_hash": sha256_text(full_text),
                    "text": piece,
                    "embedding_text": full_text,
                    "token_count": count_tokens(full_text),
                    "source_filename": unit["source_filename"],
                    "document_title": unit["document_title"],
                    "document_code": unit["document_code"],
                    "document_category": unit["document_category"],
                    "effective_date": unit.get("effective_date", "Unknown"),
                    "section_number": str(unit["section_number"]),
                    "section_title": str(unit["section_title"]),
                    "page_number": int(unit["page_number"]),
                    "page_end": int(unit.get("page_end", unit["page_number"])),
                    "content_role": role,
                    "is_table": bool(unit.get("is_table", False)),
                    "is_canonical": bool(unit.get("is_canonical", True)),
                    "duplicate_group_id": unit.get("duplicate_group_id", ""),
                    "duplicate_count": int(unit.get("duplicate_count", 1)),
                    "data_quality_flags": flag_codes,
                    "data_quality_notes": flag_notes,
                }
            )

    return chunks
