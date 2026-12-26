"""Lightweight SQLite persistence for conversations, feedback, and evaluation runs."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class SQLiteStore:
    """Thread-safe SQLite repository with WAL mode for local persistence."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    message_id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    standalone_query TEXT,
                    citations_json TEXT,
                    abstained INTEGER DEFAULT 0,
                    ambiguity_flagged INTEGER DEFAULT 0,
                    follow_ups_json TEXT,
                    usage_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id, created_at);

                CREATE TABLE IF NOT EXISTS feedback (
                    feedback_id TEXT PRIMARY KEY,
                    message_id TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    rating TEXT NOT NULL CHECK(rating IN ('up', 'down')),
                    comment TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (message_id) REFERENCES messages(message_id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS evaluation_runs (
                    run_id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    summary_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    terms_accepted_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS auth_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_user ON auth_sessions(user_id);

                CREATE TABLE IF NOT EXISTS saved_answers (
                    saved_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    message_id TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    citations_json TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, message_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_saved_answers_user
                    ON saved_answers(user_id, created_at DESC);
                """
            )
            # Safe additive migration for pre-existing local SQLite databases
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(conversations)").fetchall()
            }
            if "user_id" not in cols:
                conn.execute("ALTER TABLE conversations ADD COLUMN user_id TEXT")

    def ensure_conversation(
        self,
        conversation_id: str | None,
        title_seed: str,
        user_id: str | None = None,
    ) -> str:
        cid = conversation_id or str(uuid.uuid4())
        now = _utc_now_iso()
        title = title_seed.strip().replace("\n", " ")[:64] or "New Conversation"
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT conversation_id, user_id FROM conversations WHERE conversation_id = ?",
                (cid,),
            ).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO conversations(conversation_id, user_id, title, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (cid, user_id, title, now, now),
                )
            elif user_id and row["user_id"] and row["user_id"] != user_id:
                raise PermissionError("Conversation belongs to another user.")
            elif user_id and row["user_id"] is None:
                conn.execute(
                    "UPDATE conversations SET user_id = ? WHERE conversation_id = ?",
                    (user_id, cid),
                )
        return cid

    def add_message(
        self,
        *,
        conversation_id: str,
        role: str,
        content: str,
        standalone_query: str | None = None,
        citations: list[dict[str, Any]] | None = None,
        abstained: bool = False,
        ambiguity_flagged: bool = False,
        follow_up_suggestions: list[str] | None = None,
        usage: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        message_id = str(uuid.uuid4())
        now = _utc_now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO messages(
                    message_id, conversation_id, role, content, standalone_query,
                    citations_json, abstained, ambiguity_flagged, follow_ups_json,
                    usage_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    conversation_id,
                    role,
                    content,
                    standalone_query,
                    json.dumps(citations or []),
                    int(abstained),
                    int(ambiguity_flagged),
                    json.dumps(follow_up_suggestions or []),
                    json.dumps(usage) if usage is not None else None,
                    now,
                ),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE conversation_id = ?",
                (now, conversation_id),
            )
        return {
            "message_id": message_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "created_at": now,
        }

    def get_recent_turns(self, conversation_id: str, max_turns: int = 6) -> list[dict[str, str]]:
        if max_turns <= 0:
            return []
        limit = max_turns * 2
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at DESC, rowid DESC
                LIMIT ?
                """,
                (conversation_id, limit),
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]

    def list_conversations(
        self, limit: int = 50, user_id: str | None = None
    ) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if user_id == "guest":
                rows = conn.execute(
                    """
                    SELECT c.conversation_id, c.title, c.created_at, c.updated_at,
                           COUNT(m.message_id) AS message_count,
                           (SELECT m2.content FROM messages m2
                            WHERE m2.conversation_id = c.conversation_id
                            ORDER BY m2.created_at DESC, m2.rowid DESC LIMIT 1) AS last_content
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.conversation_id
                    WHERE c.user_id = 'guest' OR c.user_id IS NULL
                    GROUP BY c.conversation_id
                    ORDER BY c.updated_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            elif user_id is not None:
                rows = conn.execute(
                    """
                    SELECT c.conversation_id, c.title, c.created_at, c.updated_at,
                           COUNT(m.message_id) AS message_count,
                           (SELECT m2.content FROM messages m2
                            WHERE m2.conversation_id = c.conversation_id
                            ORDER BY m2.created_at DESC, m2.rowid DESC LIMIT 1) AS last_content
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.conversation_id
                    WHERE c.user_id = ?
                    GROUP BY c.conversation_id
                    ORDER BY c.updated_at DESC
                    LIMIT ?
                    """,
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT c.conversation_id, c.title, c.created_at, c.updated_at,
                           COUNT(m.message_id) AS message_count,
                           (SELECT m2.content FROM messages m2
                            WHERE m2.conversation_id = c.conversation_id
                            ORDER BY m2.created_at DESC, m2.rowid DESC LIMIT 1) AS last_content
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.conversation_id
                    GROUP BY c.conversation_id
                    ORDER BY c.updated_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        return [
            {
                "conversation_id": row["conversation_id"],
                "title": row["title"],
                "preview": (row["last_content"] or "")[:100],
                "message_count": row["message_count"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]

    def get_conversation(
        self, conversation_id: str, user_id: str | None = None
    ) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            if user_id is not None:
                conv = conn.execute(
                    "SELECT conversation_id, title, created_at, updated_at "
                    "FROM conversations WHERE conversation_id = ? AND user_id = ?",
                    (conversation_id, user_id),
                ).fetchone()
            else:
                conv = conn.execute(
                    "SELECT conversation_id, title, created_at, updated_at "
                    "FROM conversations WHERE conversation_id = ?",
                    (conversation_id,),
                ).fetchone()
            if conv is None:
                return None
            rows = conn.execute(
                """
                SELECT m.*, (
                    SELECT f.rating FROM feedback f
                    WHERE f.message_id = m.message_id
                    ORDER BY f.created_at DESC LIMIT 1
                ) AS feedback_rating
                FROM messages m
                WHERE m.conversation_id = ?
                ORDER BY m.created_at ASC, m.rowid ASC
                """,
                (conversation_id,),
            ).fetchall()

        messages = [
            {
                "message_id": row["message_id"],
                "conversation_id": row["conversation_id"],
                "role": row["role"],
                "content": row["content"],
                "standalone_query": row["standalone_query"],
                "citations": json.loads(row["citations_json"] or "[]"),
                "abstained": bool(row["abstained"]),
                "ambiguity_flagged": bool(row["ambiguity_flagged"]),
                "follow_up_suggestions": json.loads(row["follow_ups_json"] or "[]"),
                "usage": json.loads(row["usage_json"]) if row["usage_json"] else None,
                "feedback_rating": row["feedback_rating"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]
        return {
            "conversation_id": conv["conversation_id"],
            "title": conv["title"],
            "created_at": conv["created_at"],
            "updated_at": conv["updated_at"],
            "messages": messages,
        }

    def delete_conversation(
        self, conversation_id: str, user_id: str | None = None
    ) -> bool:
        with self._lock, self._connect() as conn:
            if user_id is not None:
                cur = conn.execute(
                    "DELETE FROM conversations WHERE conversation_id = ? AND user_id = ?",
                    (conversation_id, user_id),
                )
            else:
                cur = conn.execute(
                    "DELETE FROM conversations WHERE conversation_id = ?", (conversation_id,)
                )
            return cur.rowcount > 0

    def save_feedback(
        self,
        *,
        message_id: str,
        conversation_id: str,
        rating: str,
        comment: str | None = None,
    ) -> dict[str, Any]:
        feedback_id = str(uuid.uuid4())
        now = _utc_now_iso()
        with self._lock, self._connect() as conn:
            exists = conn.execute(
                "SELECT 1 FROM messages WHERE message_id = ? AND conversation_id = ?",
                (message_id, conversation_id),
            ).fetchone()
            if exists is None:
                raise KeyError("Message not found in specified conversation.")
            conn.execute(
                """
                INSERT INTO feedback(feedback_id, message_id, conversation_id, rating, comment, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (feedback_id, message_id, conversation_id, rating, comment, now),
            )
        return {
            "feedback_id": feedback_id,
            "message_id": message_id,
            "rating": rating,
            "created_at": now,
        }

    def save_evaluation_run(self, result: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO evaluation_runs(run_id, mode, summary_json, result_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    result["run_id"],
                    result["summary"]["mode"],
                    json.dumps(result["summary"]),
                    json.dumps(result),
                    result["created_at"],
                ),
            )

    def get_latest_evaluation_run(self) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT result_json FROM evaluation_runs ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        return json.loads(row["result_json"]) if row else None

    def list_evaluation_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT run_id, mode, summary_json, created_at FROM evaluation_runs "
                "ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "run_id": row["run_id"],
                "mode": row["mode"],
                "created_at": row["created_at"],
                "summary": json.loads(row["summary_json"]),
            }
            for row in rows
        ]

    # ------------------------------------------------------------------
    # Authentication: Users & Hashed Session Tokens
    # ------------------------------------------------------------------

    def ensure_guest_user(self) -> dict[str, Any]:
        """Ensure the shared non-loginable guest workspace user exists for direct dashboard use."""
        now = _utc_now_iso()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, full_name, email, created_at FROM users WHERE user_id = 'guest'"
            ).fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO users(user_id, full_name, email, password_hash, terms_accepted_at, created_at)
                    VALUES ('guest', 'Guest', 'guest@finbase.local', '!disabled!', ?, ?)
                    """,
                    (now, now),
                )
                return {
                    "user_id": "guest",
                    "full_name": "Guest",
                    "email": "guest@finbase.local",
                    "created_at": now,
                }
            return dict(row)

    def create_user(
        self, *, full_name: str, email: str, password_hash: str
    ) -> dict[str, str]:
        user_id = str(uuid.uuid4())
        now = _utc_now_iso()
        normalized_email = email.strip().lower()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users(user_id, full_name, email, password_hash, terms_accepted_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, full_name.strip(), normalized_email, password_hash, now, now),
            )
        return {
            "user_id": user_id,
            "full_name": full_name.strip(),
            "email": normalized_email,
            "created_at": now,
        }

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        normalized_email = email.strip().lower()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, full_name, email, password_hash, created_at "
                "FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()
        return dict(row) if row else None

    def create_session(self, *, token_hash: str, user_id: str, expires_at: str) -> None:
        now = _utc_now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO auth_sessions(token_hash, user_id, expires_at, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (token_hash, user_id, expires_at, now),
            )

    def get_user_by_session_hash(self, token_hash: str) -> dict[str, Any] | None:
        now = _utc_now_iso()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT u.user_id, u.full_name, u.email, u.created_at, s.expires_at
                FROM auth_sessions s
                JOIN users u ON u.user_id = s.user_id
                WHERE s.token_hash = ?
                """,
                (token_hash,),
            ).fetchone()
            if row is None:
                return None
            if row["expires_at"] <= now:
                conn.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash,))
                return None
        return {
            "user_id": row["user_id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "created_at": row["created_at"],
        }

    def delete_session(self, token_hash: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash,))

    # ------------------------------------------------------------------
    # Saved Answers, Feedback Listing & Real Dashboard Activity Summary
    # ------------------------------------------------------------------

    def save_answer(
        self,
        *,
        user_id: str,
        message_id: str,
        conversation_id: str,
        question: str,
        answer: str,
        citations: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        saved_id = str(uuid.uuid4())
        now = _utc_now_iso()
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT saved_id, created_at FROM saved_answers WHERE user_id = ? AND message_id = ?",
                (user_id, message_id),
            ).fetchone()
            if existing:
                return {
                    "saved_id": existing["saved_id"],
                    "message_id": message_id,
                    "conversation_id": conversation_id,
                    "question": question,
                    "answer": answer,
                    "citations": citations or [],
                    "created_at": existing["created_at"],
                }
            conn.execute(
                """
                INSERT INTO saved_answers(
                    saved_id, user_id, message_id, conversation_id,
                    question, answer, citations_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    saved_id,
                    user_id,
                    message_id,
                    conversation_id,
                    question,
                    answer,
                    json.dumps(citations or []),
                    now,
                ),
            )
        return {
            "saved_id": saved_id,
            "message_id": message_id,
            "conversation_id": conversation_id,
            "question": question,
            "answer": answer,
            "citations": citations or [],
            "created_at": now,
        }

    def list_saved_answers(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT saved_id, message_id, conversation_id, question, answer, citations_json, created_at
                FROM saved_answers
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [
            {
                "saved_id": row["saved_id"],
                "message_id": row["message_id"],
                "conversation_id": row["conversation_id"],
                "question": row["question"],
                "answer": row["answer"],
                "citations": json.loads(row["citations_json"] or "[]"),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def delete_saved_answer(self, *, saved_id: str, user_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM saved_answers WHERE saved_id = ? AND user_id = ?",
                (saved_id, user_id),
            )
            return cur.rowcount > 0

    def list_feedback(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT f.feedback_id, f.message_id, f.conversation_id, f.rating, f.comment, f.created_at,
                       m.content AS answer_preview
                FROM feedback f
                JOIN conversations c ON c.conversation_id = f.conversation_id
                LEFT JOIN messages m ON m.message_id = f.message_id
                WHERE c.user_id = ? OR (? = 'guest' AND c.user_id IS NULL)
                ORDER BY f.created_at DESC
                LIMIT ?
                """,
                (user_id, user_id, limit),
            ).fetchall()
        return [
            {
                "feedback_id": row["feedback_id"],
                "message_id": row["message_id"],
                "conversation_id": row["conversation_id"],
                "rating": row["rating"],
                "comment": row["comment"],
                "answer_preview": (row["answer_preview"] or "")[:180],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def get_user_activity_summary(self, user_id: str) -> dict[str, Any]:
        """Compute strictly real per-user activity stats from SQLite records."""
        from datetime import timedelta

        today = datetime.now(UTC).date()
        week_start = today - timedelta(days=6)
        daily_counts: dict[str, int] = {
            (week_start + timedelta(days=i)).isoformat(): 0 for i in range(7)
        }

        with self._lock, self._connect() as conn:
            user_msgs = conn.execute(
                """
                SELECT m.created_at
                FROM messages m
                JOIN conversations c ON c.conversation_id = m.conversation_id
                WHERE (c.user_id = ? OR (? = 'guest' AND c.user_id IS NULL)) AND m.role = 'user'
                ORDER BY m.created_at DESC
                """,
                (user_id, user_id),
            ).fetchall()

            assistant_msgs = conn.execute(
                """
                SELECT m.citations_json, m.usage_json, m.created_at
                FROM messages m
                JOIN conversations c ON c.conversation_id = m.conversation_id
                WHERE (c.user_id = ? OR (? = 'guest' AND c.user_id IS NULL)) AND m.role = 'assistant'
                """,
                (user_id, user_id),
            ).fetchall()

            saved_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM saved_answers WHERE user_id = ?",
                (user_id,),
            ).fetchone()["cnt"]

        total_queries = len(user_msgs)
        last_activity_at = user_msgs[0]["created_at"] if user_msgs else None
        queries_this_week = 0
        for row in user_msgs:
            day_str = str(row["created_at"])[:10]
            if day_str in daily_counts:
                daily_counts[day_str] += 1
                queries_this_week += 1

        docs_accessed: set[str] = set()
        latencies: list[float] = []
        for row in assistant_msgs:
            try:
                cits = json.loads(row["citations_json"] or "[]")
                for c in cits:
                    fn = c.get("source_filename")
                    if fn:
                        docs_accessed.add(str(fn))
            except Exception:
                pass
            if row["usage_json"]:
                try:
                    usage = json.loads(row["usage_json"])
                    lat = float(usage.get("total_latency_ms", 0.0) or 0.0)
                    if lat > 0:
                        latencies.append(lat)
                except Exception:
                    pass

        avg_response_ms = (
            round(sum(latencies) / len(latencies), 1) if latencies else None
        )
        return {
            "total_queries": total_queries,
            "saved_answers_count": int(saved_count),
            "last_activity_at": last_activity_at,
            "queries_this_week": queries_this_week,
            "documents_accessed_count": len(docs_accessed),
            "avg_response_time_ms": avg_response_ms,
            "daily_activity": [
                {"date": day, "queries": count} for day, count in daily_counts.items()
            ],
        }
