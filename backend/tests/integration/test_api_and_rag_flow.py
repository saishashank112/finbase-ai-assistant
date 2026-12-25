"""Integration tests for FastAPI routes, RAG pipeline, failure cases, and admin auth."""

from __future__ import annotations

import json
from pathlib import Path

from app.core.config import Settings
from app.main import create_app
from app.rag.generators.base import GenerationResult, LLMProvider
from fastapi.testclient import TestClient


class FakeLLMProvider(LLMProvider):
    provider_name = "mock"
    model_name = "mock-1"

    def __init__(self, response_json: dict | str):
        self._resp = response_json

    def generate(self, **kwargs) -> GenerationResult:
        text = self._resp if isinstance(self._resp, str) else json.dumps(self._resp)
        return GenerationResult(
            text=text,
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=120,
            completion_tokens=40,
            total_tokens=160,
            estimated_cost_usd=0.000042,
            latency_ms=12.0,
        )


def _make_test_app(tmp_path: Path, chunks: list[dict] | None = None):
    cfg = Settings(
        app_env="test",
        admin_api_key="test-admin-secret",
        chroma_persist_dir=str(tmp_path / "chroma"),
        sqlite_db_path=str(tmp_path / "finbase.db"),
        processed_dir=str(tmp_path / "processed"),
        evaluation_dir=str(tmp_path / "eval"),
        gemini_api_key="",
        auto_ingest_if_empty=False,
    )
    app = create_app(cfg)
    return app, cfg


def test_health_and_admin_auth(tmp_path: Path):
    app, _ = _make_test_app(tmp_path)
    with TestClient(app) as client:
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["llm_configured"] is False

        # Admin routes blocked without key
        r_unauth = client.post("/api/v1/admin/ingestion/run")
        assert r_unauth.status_code == 401
        r_bad = client.post(
            "/api/v1/evaluation/run",
            json={"mode": "retrieval"},
            headers={"X-Admin-API-Key": "wrong"},
        )
        assert r_bad.status_code == 401


def test_chat_flow_citations_account_refusal_and_feedback(tmp_path: Path):
    app, _ = _make_test_app(tmp_path)
    with TestClient(app) as client:
        container = app.state.container
        # Stub retrieval hit and fake LLM for deterministic end-to-end API testing
        container.retrieval_service.retrieve = lambda query, **kwargs: {
            "chunks": [
                {
                    "chunk_id": "FB-POL-PL__S6.2__P3",
                    "text": "The foreclosure charge is 3% of the outstanding principal prior to 24 months.",
                    "source_filename": "sample_5.pdf",
                    "document_title": "FinBase Personal Loans",
                    "document_code": "FB-POL-PL-2026-V4",
                    "document_category": "Personal Loans",
                    "section_number": "6.2",
                    "section_title": "Foreclosure Charges & Rules",
                    "page_number": 3,
                    "page_end": 3,
                    "content_role": "core_policy",
                    "relevance_score": 0.89,
                    "retrieval_method": "hybrid",
                    "data_quality_flags": [],
                    "data_quality_notes": [],
                }
            ],
            "strategy": "hybrid",
            "latency_ms": 5.2,
            "max_dense_score": 0.89,
            "max_relevance_score": 0.89,
            "candidate_count": 1,
        }
        container.rag_pipeline.set_llm_provider(
            FakeLLMProvider(
                {
                    "answer": "The foreclosure charge is 3% prior to 24 months [C1].",
                    "cited_ids": ["C1", "C99"],  # C99 should be stripped!
                    "abstained": False,
                    "ambiguity_flagged": False,
                    "follow_up_suggestions": ["What about after 24 months?"],
                }
            )
        )

        res = client.post("/api/v1/chat", json={"query": "What is the foreclosure charge?"})
        assert res.status_code == 200
        data = res.json()
        assert data["abstained"] is False
        assert len(data["citations"]) == 1
        assert data["citations"][0]["section_number"] == "6.2"
        assert "[C99]" not in data["answer"]

        cid = data["conversation_id"]
        mid = data["message_id"]

        # Conversation persistence
        conv = client.get(f"/api/v1/conversations/{cid}")
        assert conv.status_code == 200
        assert len(conv.json()["messages"]) == 2

        # Feedback persistence
        fb = client.post(
            "/api/v1/feedback",
            json={"conversation_id": cid, "message_id": mid, "rating": "up"},
        )
        assert fb.status_code == 201

        # Account-specific refusal without calling LLM
        acc = client.post("/api/v1/chat", json={"query": "Can you check my account balance?"})
        assert acc.status_code == 200
        assert acc.json()["abstained"] is True

        # Delete conversation
        d_res = client.delete(f"/api/v1/conversations/{cid}")
        assert d_res.status_code == 204
        assert client.get(f"/api/v1/conversations/{cid}").status_code == 404


def test_empty_retrieval_abstains_safely(tmp_path: Path):
    app, _ = _make_test_app(tmp_path)
    with TestClient(app) as client:
        container = app.state.container
        container.retrieval_service.retrieve = lambda query, **kwargs: {
            "chunks": [],
            "strategy": "hybrid",
            "latency_ms": 3.0,
            "max_dense_score": 0.1,
            "max_relevance_score": 0.1,
            "candidate_count": 0,
        }
        res = client.post("/api/v1/chat", json={"query": "What is the FinBase Home Loan rate?"})
        assert res.status_code == 200
        body = res.json()
        assert body["abstained"] is True
        assert body["citations"] == []
