"""Evaluation results & admin-protected evaluation execution endpoints."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends

from app.api.dependencies.services import ServiceContainer, get_container, require_admin
from app.core.exceptions import ResourceNotFoundError
from app.schemas.evaluation import EvaluationRunRequest, EvaluationRunResult

router = APIRouter(tags=["Evaluation"])


@router.get("/evaluation/results", response_model=EvaluationRunResult)
def get_latest_evaluation_results(
    container: ServiceContainer = Depends(get_container),
) -> EvaluationRunResult:
    latest = container.store.get_latest_evaluation_run()
    if latest is None:
        latest_path = container.settings.evaluation_path / "results" / "latest.json"
        if latest_path.exists():
            latest = json.loads(latest_path.read_text(encoding="utf-8"))
    if latest is None:
        raise ResourceNotFoundError(
            "No real evaluation runs have been recorded yet. Run scripts/evaluate_rag.py first."
        )
    return EvaluationRunResult(**latest)


@router.get("/evaluation/runs")
def list_evaluation_runs(
    limit: int = 20,
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    runs = container.store.list_evaluation_runs(limit=max(1, min(limit, 100)))
    if runs:
        return runs
    # Fallback to saved ablation/run files if DB was freshly created
    results_dir = container.settings.evaluation_path / "results"
    if not results_dir.exists():
        return []
    out: list[dict[str, Any]] = []
    for f in sorted(results_dir.glob("eval-*.json"), reverse=True)[:limit]:
        data = json.loads(f.read_text(encoding="utf-8"))
        out.append(
            {
                "run_id": data["run_id"],
                "mode": data["summary"]["mode"],
                "created_at": data["created_at"],
                "summary": data["summary"],
            }
        )
    return out


@router.post(
    "/evaluation/run",
    response_model=EvaluationRunResult,
    dependencies=[Depends(require_admin)],
    tags=["Admin"],
)
def run_evaluation(
    payload: EvaluationRunRequest,
    container: ServiceContainer = Depends(get_container),
) -> EvaluationRunResult:
    result = container.evaluator.run(
        mode=payload.mode,
        retrieval_strategy=payload.retrieval_strategy,
        use_reranker=payload.use_reranker,
        top_k=payload.top_k,
        max_questions=payload.max_questions,
        save_to_disk=True,
    )
    return EvaluationRunResult(**result)
