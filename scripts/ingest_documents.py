"""CLI script to run the FinBase document ingestion pipeline independently."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.ingestion.pipeline import run_full_ingestion  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest FinBase PDFs into ChromaDB.")
    parser.add_argument(
        "--force-reindex",
        action="store_true",
        help="Delete and rebuild the ChromaDB collection from scratch.",
    )
    parser.add_argument(
        "--embedding-model",
        type=str,
        default=None,
        help="Override embedding model name for benchmarking.",
    )
    parser.add_argument("--chunk-size", type=int, default=None, help="Override chunk size (tokens).")
    parser.add_argument("--chunk-overlap", type=int, default=None, help="Override chunk overlap (tokens).")
    args = parser.parse_args()

    settings = get_settings()
    if args.embedding_model:
        settings.embedding_model = args.embedding_model
    if args.chunk_size:
        settings.chunk_size_tokens = args.chunk_size
    if args.chunk_overlap is not None:
        settings.chunk_overlap_tokens = args.chunk_overlap

    configure_logging(settings.log_level)
    report = run_full_ingestion(settings, force_reindex=args.force_reindex)
    print("\n=== Ingestion Report ===")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
