"""Query processing: validation, lightweight heuristic & optional LLM follow-up rewriting."""

from __future__ import annotations

import re

from app.core.security import sanitize_user_query

_FOLLOW_UP_PRONOUNS = re.compile(
    r"\b(it|its|that|this|those|these|they|them|their|same|above|also|what about|and for|how about)\b",
    re.IGNORECASE,
)


def needs_rewrite(query: str, history: list[dict[str, str]]) -> bool:
    """Heuristic check whether a user message depends on prior conversation turns."""
    if not history:
        return False
    word_count = len(query.split())
    if word_count <= 4:
        return True
    return bool(_FOLLOW_UP_PRONOUNS.search(query))


def build_heuristic_standalone_query(query: str, history: list[dict[str, str]]) -> str:
    """Deterministic fallback combining the previous user question with the follow-up."""
    prev_user_turns = [t["content"] for t in history if t.get("role") == "user"]
    if not prev_user_turns:
        return query
    last_topic = prev_user_turns[-1].strip().rstrip("?")
    return f"{last_topic} — {query}"


def process_query(
    raw_query: str,
    *,
    max_length: int = 2000,
    history: list[dict[str, str]] | None = None,
    llm_rewriter=None,
    enable_rewrite: bool = True,
) -> tuple[str, str]:
    """Sanitize query and rewrite follow-ups into standalone search queries.

    Returns (sanitized_query, standalone_query).
    """
    sanitized = sanitize_user_query(raw_query, max_length=max_length)
    hist = history or []
    if not enable_rewrite or not needs_rewrite(sanitized, hist):
        return sanitized, sanitized

    if llm_rewriter is not None:
        try:
            rewritten = llm_rewriter(sanitized, hist)
            if rewritten and rewritten.strip():
                return sanitized, sanitize_user_query(rewritten.strip(), max_length=max_length)
        except Exception:
            pass  # Safe fallback to heuristic context expansion

    return sanitized, build_heuristic_standalone_query(sanitized, hist)
