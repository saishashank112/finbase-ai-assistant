"""Reproducible RAG evaluation runner saving real metrics to disk and SQLite."""

from __future__ import annotations

import json
import math
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.sqlite_store import SQLiteStore
from app.evaluation.metrics.retrieval_metrics import (
    abstention_accuracy,
    citation_accuracy_score,
    groundedness_lexical_score,
    key_fact_coverage,
    retrieval_metrics_for_case,
)
from app.rag.pipeline import RAGPipeline
from app.retrieval.query_processor import build_heuristic_standalone_query
from app.retrieval.service import RetrievalService

logger = get_logger(__name__)


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def _p95(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return round(ordered[idx], 2)


def load_golden_dataset(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Evaluation dataset not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "cases" in data:
        return list(data["cases"])
    if isinstance(data, list):
        return data
    raise ValueError("Invalid golden dataset format: expected list or {'cases': [...]}.")


class RAGEvaluator:
    """Runs measurable retrieval-only or full end-to-end RAG evaluation."""

    def __init__(
        self,
        *,
        settings: Settings,
        retrieval_service: RetrievalService,
        rag_pipeline: RAGPipeline,
        store: SQLiteStore,
    ):
        self.settings = settings
        self.retrieval_service = retrieval_service
        self.rag_pipeline = rag_pipeline
        self.store = store

    def run(
        self,
        *,
        mode: str = "retrieval",
        retrieval_strategy: str | None = None,
        use_reranker: bool | None = None,
        top_k: int | None = None,
        max_questions: int | None = None,
        dataset_path: Path | None = None,
        save_to_disk: bool = True,
    ) -> dict[str, Any]:
        ds_path = dataset_path or (self.settings.evaluation_path / "golden_dataset.json")
        cases = load_golden_dataset(ds_path)
        if max_questions is not None:
            cases = cases[:max_questions]

        active_strategy = retrieval_strategy or self.settings.retrieval_strategy
        active_rerank = self.settings.use_reranker if use_reranker is None else use_reranker
        active_top_k = top_k or self.settings.retrieval_top_k

        run_id = f"eval-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        case_results: list[dict[str, Any]] = []
        cat_buckets: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))

        r3_vals: list[float] = []
        r5_vals: list[float] = []
        p3_vals: list[float] = []
        p5_vals: list[float] = []
        mrr_vals: list[float] = []
        ans_vals: list[float] = []
        grd_vals: list[float] = []
        cit_vals: list[float] = []
        abs_vals: list[float] = []
        ret_lat: list[float] = []
        tot_lat: list[float] = []
        errors = 0
        total_tokens = 0
        total_cost = 0.0

        # Track multi-turn conversations strictly per sequence group
        session_history: dict[str, list[dict[str, str]]] = {}
        session_conv_ids: dict[str, str] = {}

        for case in cases:
            cid = case["id"]
            cat = case.get("category", "general")
            query = case["question"]
            expected_sources = case.get("expected_sources", [])
            expected_abstain = bool(case.get("expected_abstain", False))
            expected_ambiguity = bool(case.get("expected_ambiguity", False))
            required_facts = case.get("required_facts", [])
            seq_id = case.get("conversation_group")

            try:
                hist = session_history.get(seq_id, []) if seq_id else []
                if mode == "retrieval":
                    search_q = (
                        build_heuristic_standalone_query(query, hist)
                        if hist and case.get("is_follow_up")
                        else query
                    )
                    ret = self.retrieval_service.retrieve(
                        search_q,
                        strategy=active_strategy,
                        top_k=max(5, active_top_k),
                        use_reranker=active_rerank,
                        apply_threshold=expected_abstain,
                    )
                    hits = ret["chunks"]
                    ret_lat.append(ret["latency_ms"])
                    tot_lat.append(ret["latency_ms"])
                    row: dict[str, Any] = {
                        "id": cid,
                        "category": cat,
                        "question": query,
                        "standalone_query": search_q,
                        "expected_sources": expected_sources,
                        "retrieved_sources": [
                            {
                                "source_filename": h["source_filename"],
                                "section_number": h["section_number"],
                                "page_number": h["page_number"],
                                "relevance_score": h["relevance_score"],
                                "content_role": h.get("content_role", ""),
                            }
                            for h in hits[:5]
                        ],
                        "retrieval_latency_ms": ret["latency_ms"],
                        "expected_abstain": expected_abstain,
                        "expected_ambiguity": expected_ambiguity,
                    }
                    if expected_sources and not expected_abstain:
                        rm = retrieval_metrics_for_case(hits, expected_sources, (3, 5))
                        row.update(rm)
                        r3_vals.append(rm["recall_at_3"])
                        r5_vals.append(rm["recall_at_5"])
                        p3_vals.append(rm["precision_at_3"])
                        p5_vals.append(rm["precision_at_5"])
                        mrr_vals.append(rm["mrr"])
                        for mk, mv in rm.items():
                            cat_buckets[cat][mk].append(mv)
                    if expected_abstain:
                        abstained_ok = 1.0 if len(hits) == 0 else 0.0
                        row["abstention_score"] = abstained_ok
                        abs_vals.append(abstained_ok)
                        cat_buckets[cat]["abstention_accuracy"].append(abstained_ok)

                    if seq_id:
                        session_history.setdefault(seq_id, []).append({"role": "user", "content": query})
                    case_results.append(row)

                else:
                    conv_id = session_conv_ids.get(seq_id) if seq_id else None
                    rag_out = self.rag_pipeline.answer(
                        query=query,
                        conversation_id=conv_id,
                        retrieval_strategy=active_strategy,
                        persist=bool(seq_id),
                    )
                    if seq_id and "conversation_id" in rag_out:
                        session_conv_ids[seq_id] = rag_out["conversation_id"]
                        session_history.setdefault(seq_id, []).append({"role": "user", "content": query})

                    usage = rag_out["usage"]
                    ret_lat.append(usage["retrieval_latency_ms"])
                    tot_lat.append(usage["total_latency_ms"])
                    total_tokens += int(usage.get("total_tokens", 0))
                    total_cost += float(usage.get("estimated_cost_usd", 0.0))

                    citations = rag_out["citations"]
                    ans_text = rag_out["answer"]

                    rm = (
                        retrieval_metrics_for_case(citations, expected_sources, (3, 5))
                        if expected_sources and not expected_abstain
                        else {}
                    )
                    if rm:
                        r3_vals.append(rm["recall_at_3"])
                        r5_vals.append(rm["recall_at_5"])
                        p3_vals.append(rm["precision_at_3"])
                        p5_vals.append(rm["precision_at_5"])
                        mrr_vals.append(rm["mrr"])
                        for mk, mv in rm.items():
                            cat_buckets[cat][mk].append(mv)

                    a_score = (
                        key_fact_coverage(ans_text, required_facts)
                        if required_facts
                        else (1.0 if (expected_abstain and rag_out["abstained"]) else 0.0)
                    )
                    g_score = (
                        1.0
                        if (expected_abstain and rag_out["abstained"])
                        else groundedness_lexical_score(ans_text, citations)
                    )
                    c_score = citation_accuracy_score(citations, expected_sources)
                    ab_score = abstention_accuracy(
                        expected_abstain=expected_abstain,
                        actual_abstained=rag_out["abstained"],
                        expected_ambiguity=expected_ambiguity,
                        actual_ambiguity=rag_out["ambiguity_flagged"],
                        answer=ans_text,
                    )
                    ans_vals.append(a_score)
                    grd_vals.append(g_score)
                    cit_vals.append(c_score)
                    abs_vals.append(ab_score)
                    cat_buckets[cat]["answer_correctness"].append(a_score)
                    cat_buckets[cat]["groundedness"].append(g_score)
                    cat_buckets[cat]["citation_accuracy"].append(c_score)
                    cat_buckets[cat]["abstention_accuracy"].append(ab_score)

                    case_results.append(
                        {
                            "id": cid,
                            "category": cat,
                            "question": query,
                            "standalone_query": rag_out["standalone_query"],
                            "answer": ans_text,
                            "expected_answer": case.get("expected_answer", ""),
                            "citations": citations,
                            "abstained": rag_out["abstained"],
                            "ambiguity_flagged": rag_out["ambiguity_flagged"],
                            "answer_correctness": a_score,
                            "groundedness": g_score,
                            "citation_accuracy": c_score,
                            "abstention_score": ab_score,
                            "latency_ms": usage["total_latency_ms"],
                            **rm,
                        }
                    )
            except Exception as exc:
                errors += 1
                logger.warning("Evaluation case %s failed: %s", cid, exc)
                case_results.append({"id": cid, "category": cat, "question": query, "error": str(exc)})

        by_category = {
            cat: {mk: _avg(mv) for mk, mv in bucket.items()}
            for cat, bucket in sorted(cat_buckets.items())
        }
        notes = []
        if mode == "retrieval":
            notes.append(
                "Retrieval-only mode ran offline without an LLM API key. Answer correctness, "
                "groundedness, and citation scores require mode='full' with GEMINI_API_KEY or OPENAI_API_KEY."
            )

        result = {
            "run_id": run_id,
            "created_at": datetime.now(UTC).isoformat(),
            "embedding_model": self.settings.embedding_model,
            "llm_provider": self.settings.llm_provider if mode == "full" else None,
            "llm_model": self.settings.active_llm_model if mode == "full" else None,
            "summary": {
                "dataset_size": len(load_golden_dataset(ds_path)),
                "evaluated_count": len(cases),
                "mode": mode,
                "retrieval_strategy": f"{active_strategy}+rerank" if active_rerank else active_strategy,
                "use_reranker": active_rerank,
                "top_k": active_top_k,
                "recall_at_3": _avg(r3_vals),
                "recall_at_5": _avg(r5_vals),
                "precision_at_3": _avg(p3_vals),
                "precision_at_5": _avg(p5_vals),
                "mrr": _avg(mrr_vals),
                "answer_correctness": _avg(ans_vals) if mode == "full" else None,
                "groundedness": _avg(grd_vals) if mode == "full" else None,
                "citation_accuracy": _avg(cit_vals) if mode == "full" else None,
                "abstention_accuracy": _avg(abs_vals),
                "avg_retrieval_latency_ms": _avg(ret_lat),
                "p95_retrieval_latency_ms": _p95(ret_lat),
                "avg_total_latency_ms": _avg(tot_lat),
                "error_rate": round(errors / max(1, len(cases)), 4),
                "total_tokens": total_tokens,
                "estimated_cost_usd": round(total_cost, 6),
            },
            "by_category": by_category,
            "cases": case_results,
            "notes": notes,
        }

        if save_to_disk:
            out_dir = self.settings.evaluation_path / "results"
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{run_id}.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            (out_dir / "latest.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.store.save_evaluation_run(result)

        return result
