"""Evaluation runner and results schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class EvaluationRunRequest(BaseModel):
    mode: Literal["retrieval", "full"] = "retrieval"
    retrieval_strategy: Literal["dense", "bm25", "hybrid"] | None = None
    use_reranker: bool | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)
    max_questions: int | None = Field(default=None, ge=1, le=200)


class EvaluationSummaryMetrics(BaseModel):
    dataset_size: int
    evaluated_count: int
    mode: str
    retrieval_strategy: str
    use_reranker: bool
    top_k: int
    recall_at_3: float | None = None
    recall_at_5: float | None = None
    precision_at_3: float | None = None
    precision_at_5: float | None = None
    mrr: float | None = None
    answer_correctness: float | None = None
    groundedness: float | None = None
    citation_accuracy: float | None = None
    abstention_accuracy: float | None = None
    avg_retrieval_latency_ms: float | None = None
    p95_retrieval_latency_ms: float | None = None
    avg_total_latency_ms: float | None = None
    error_rate: float = 0.0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0


class EvaluationRunResult(BaseModel):
    run_id: str
    created_at: str
    embedding_model: str
    llm_provider: str | None = None
    llm_model: str | None = None
    summary: EvaluationSummaryMetrics
    by_category: dict[str, dict[str, Any]] = Field(default_factory=dict)
    cases: list[dict[str, Any]] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
