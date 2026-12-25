"""CLI script to execute reproducible RAG evaluations and strategy ablations."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.api.dependencies.services import build_service_container  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.retrieval.reranker import CrossEncoderReranker  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the FinBase RAG pipeline.")
    parser.add_argument("--mode", choices=("retrieval", "full"), default="retrieval")
    parser.add_argument("--strategy", choices=("dense", "bm25", "hybrid"), default=None)
    parser.add_argument("--rerank", action="store_true", help="Enable Cross-Encoder reranking.")
    parser.add_argument("--top-k", type=int, default=6)
    parser.add_argument("--max-questions", type=int, default=None)
    parser.add_argument(
        "--ablate",
        action="store_true",
        help="Compare dense vs bm25 vs hybrid (+ rerank) retrieval strategies and save comparison JSON.",
    )
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    container = build_service_container(settings)

    if args.ablate:
        comparison = []
        combos = [
            ("dense", False),
            ("bm25", False),
            ("hybrid", False),
            ("hybrid", True),
        ]
        for strat, use_rr in combos:
            if use_rr and container.retrieval_service.reranker is None:
                container.retrieval_service.reranker = CrossEncoderReranker(settings.reranker_model)
            res = container.evaluator.run(
                mode="retrieval",
                retrieval_strategy=strat,
                use_reranker=use_rr,
                top_k=args.top_k,
                save_to_disk=(strat == "hybrid" and not use_rr),
            )
            comparison.append(
                {
                    "strategy": res["summary"]["retrieval_strategy"],
                    "recall_at_3": res["summary"]["recall_at_3"],
                    "recall_at_5": res["summary"]["recall_at_5"],
                    "precision_at_3": res["summary"]["precision_at_3"],
                    "precision_at_5": res["summary"]["precision_at_5"],
                    "mrr": res["summary"]["mrr"],
                    "abstention_accuracy": res["summary"]["abstention_accuracy"],
                    "avg_latency_ms": res["summary"]["avg_retrieval_latency_ms"],
                    "p95_latency_ms": res["summary"]["p95_retrieval_latency_ms"],
                }
            )
        out_path = settings.evaluation_path / "results" / "ablation_comparison.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")
        print("\n=== Retrieval Strategy Ablation ===")
        print(json.dumps(comparison, indent=2))
        return 0

    if args.rerank and container.retrieval_service.reranker is None:
        container.retrieval_service.reranker = CrossEncoderReranker(settings.reranker_model)

    result = container.evaluator.run(
        mode=args.mode,
        retrieval_strategy=args.strategy,
        use_reranker=args.rerank if args.rerank else None,
        top_k=args.top_k,
        max_questions=args.max_questions,
        save_to_disk=True,
    )
    print("\n=== Evaluation Summary ===")
    print(json.dumps(result["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
