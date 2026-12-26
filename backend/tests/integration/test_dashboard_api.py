"""Integration tests for user-scoped dashboard summary, saved answers, isolation, feedback GET, and PDF download."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_app(tmp_path: Path):
    docs_dir = tmp_path / "docs"
    processed_dir = tmp_path / "processed"
    docs_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Minimal valid PDF file registered in inventory.json
    sample_pdf = docs_dir / "sample_1.pdf"
    sample_pdf.write_bytes(b"%PDF-1.4\n%FinBase test pdf\n%%EOF\n")
    (processed_dir / "inventory.json").write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "filename": "sample_1.pdf",
                        "document_title": "Fixed Deposits & Wealth",
                        "document_code": "FB-POL-FD-2026",
                        "effective_date": "2026-01-01",
                        "issuing_authority": "FinBase",
                        "classification": "Official",
                        "page_count": 2,
                        "document_category": "Fixed Deposits & Wealth",
                        "sha256": "abc",
                        "processing_status": "processed",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    cfg = Settings(
        app_env="test",
        documents_dir=str(docs_dir),
        chroma_persist_dir=str(tmp_path / "chroma"),
        sqlite_db_path=str(tmp_path / "finbase.db"),
        processed_dir=str(processed_dir),
        evaluation_dir=str(tmp_path / "eval"),
        gemini_api_key="",
        auto_ingest_if_empty=False,
    )
    return create_app(cfg)


def _signup(client: TestClient, full_name: str, email: str) -> tuple[str, str]:
    res = client.post(
        "/api/v1/auth/signup",
        json={
            "full_name": full_name,
            "email": email,
            "password": "Password1",
            "confirm_password": "Password1",
            "terms_accepted": True,
        },
    )
    assert res.status_code == 201
    body = res.json()
    return body["access_token"], body["user"]["user_id"]


def test_dashboard_summary_saved_answers_user_isolation_and_download(tmp_path: Path):
    app = _make_app(tmp_path)
    with TestClient(app) as client:
        # Direct guest access works out of the box with zero sign-in wall
        guest_sum = client.get("/api/v1/dashboard/summary")
        assert guest_sum.status_code == 200
        assert guest_sum.json()["user"]["user_id"] == "guest"
        assert guest_sum.json()["activity"]["total_queries"] == 0
        assert client.get("/api/v1/saved-answers").status_code == 200
        assert client.get("/api/v1/feedback").status_code == 200

        token_a, user_a_id = _signup(client, "User Alpha", "alpha@finbase.test")
        client.cookies.clear()
        token_b, _user_b_id = _signup(client, "User Beta", "beta@finbase.test")
        client.cookies.clear()

        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # Initial empty state for User A has honest zeroes
        summary_a0 = client.get("/api/v1/dashboard/summary", headers=headers_a)
        assert summary_a0.status_code == 200
        act0 = summary_a0.json()["activity"]
        assert act0["total_queries"] == 0
        assert act0["saved_answers_count"] == 0
        assert act0["queries_this_week"] == 0
        assert act0["documents_accessed_count"] == 0
        assert act0["avg_response_time_ms"] is None
        assert len(act0["daily_activity"]) == 7

        # Seed a real conversation + messages owned by User A in SQLite
        store = app.state.container.store
        store.ensure_conversation("conv-a1", "What is the UPI limit?", user_id=user_a_id)
        store.add_message(
            conversation_id="conv-a1",
            role="user",
            content="What is the UPI limit?",
        )
        assistant_msg = store.add_message(
            conversation_id="conv-a1",
            role="assistant",
            content="Daily UPI limit is ₹1,00,000.",
            citations=[{"source_filename": "sample_2.pdf", "section_number": "1", "page_number": 1}],
            usage={"total_latency_ms": 1200},
        )
        msg_a_id = assistant_msg["message_id"]

        # User A saves the answer
        saved_res = client.post(
            "/api/v1/saved-answers",
            headers=headers_a,
            json={
                "message_id": msg_a_id,
                "conversation_id": "conv-a1",
                "question": "What is the UPI limit?",
                "answer": "Daily UPI limit is ₹1,00,000.",
                "citations": [{"source_filename": "sample_2.pdf"}],
            },
        )
        assert saved_res.status_code == 201
        saved_id = saved_res.json()["saved_id"]

        # Dashboard summary for User A reflects real DB records
        summary_a1 = client.get("/api/v1/dashboard/summary", headers=headers_a)
        assert summary_a1.status_code == 200
        body_a1 = summary_a1.json()
        assert body_a1["user"]["full_name"] == "User Alpha"
        assert body_a1["activity"]["total_queries"] == 1
        assert body_a1["activity"]["saved_answers_count"] == 1
        assert body_a1["activity"]["queries_this_week"] == 1
        assert body_a1["activity"]["documents_accessed_count"] == 1
        assert body_a1["activity"]["avg_response_time_ms"] == 1200.0
        assert len(body_a1["recent_conversations"]) == 1

        # Cross-user isolation: User B cannot view/delete User A's conversation or saved answer
        assert client.get("/api/v1/conversations", headers=headers_b).json() == []
        assert client.get("/api/v1/conversations/conv-a1", headers=headers_b).status_code == 404
        assert client.delete("/api/v1/conversations/conv-a1", headers=headers_b).status_code == 404
        assert client.get("/api/v1/saved-answers", headers=headers_b).json() == []
        assert client.delete(f"/api/v1/saved-answers/{saved_id}", headers=headers_b).status_code == 404

        # User A submits feedback and retrieves it via GET /api/v1/feedback
        fb_post = client.post(
            "/api/v1/feedback",
            headers=headers_a,
            json={"message_id": msg_a_id, "conversation_id": "conv-a1", "rating": "up"},
        )
        assert fb_post.status_code == 201
        fb_list_a = client.get("/api/v1/feedback", headers=headers_a)
        assert fb_list_a.status_code == 200
        assert len(fb_list_a.json()) == 1
        assert fb_list_a.json()[0]["rating"] == "up"
        assert client.get("/api/v1/feedback", headers=headers_b).json() == []

        # User A can delete their own saved answer
        assert client.delete(f"/api/v1/saved-answers/{saved_id}", headers=headers_a).status_code == 204

        # PDF download works for allowlisted file and blocks path traversal / unknown files
        dl_inline = client.get("/api/v1/knowledge-base/documents/sample_1.pdf/download?inline=true")
        assert dl_inline.status_code == 200
        assert dl_inline.headers["content-type"].startswith("application/pdf")
        assert "inline;" in dl_inline.headers["content-disposition"]

        dl_attach = client.get("/api/v1/knowledge-base/documents/sample_1.pdf/download?inline=false")
        assert dl_attach.status_code == 200
        assert "attachment;" in dl_attach.headers["content-disposition"]

        assert client.get("/api/v1/knowledge-base/documents/unknown.pdf/download").status_code == 404
        assert client.get("/api/v1/knowledge-base/documents/..%2Ffinbase.db/download").status_code == 404
