"""Isolated bounded conversation memory backed by SQLite."""

from __future__ import annotations

from app.db.sqlite_store import SQLiteStore


class ConversationMemory:
    """Provides safe, isolated per-conversation history retrieval."""

    def __init__(self, store: SQLiteStore, max_turns: int = 6):
        self.store = store
        self.max_turns = max_turns

    def ensure_session(
        self, conversation_id: str | None, first_query: str, user_id: str | None = None
    ) -> str:
        return self.store.ensure_conversation(conversation_id, first_query, user_id=user_id)

    def get_history(self, conversation_id: str) -> list[dict[str, str]]:
        return self.store.get_recent_turns(conversation_id, max_turns=self.max_turns)
