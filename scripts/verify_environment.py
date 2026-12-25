"""CLI script to verify runtime environment, documents, index, and API key status."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.vectorstore.chroma_store import ChromaVectorStore  # noqa: E402


def main() -> int:
    print("=== FinBase AI Assistant — Environment Verification ===")
    print(f"Python version : {sys.version.split()[0]}")
    ok = True

    for pkg in ("fastapi", "fitz", "pdfplumber", "docx", "chromadb", "sentence_transformers", "rank_bm25"):
        try:
            __import__(pkg)
            print(f"  [OK] {pkg}")
        except ImportError:
            print(f"  [MISSING] {pkg}")
            ok = False

    settings = get_settings()
    pdfs = sorted(settings.documents_path.glob("*.pdf"))
    print(f"\nDocuments dir  : {settings.documents_path} ({len(pdfs)} PDFs)")
    if len(pdfs) < 6:
        print("  [WARN] Expected 6 official knowledge-base PDFs.")
        ok = False

    store = ChromaVectorStore(
        persist_dir=settings.chroma_path,
        collection_name=settings.chroma_collection_name,
        embedding_model=settings.embedding_model,
    )
    info = store.get_collection_metadata()
    print(f"Chroma index   : {info['count']} chunks (model={info['metadata'].get('embedding_model', 'none')})")
    print(f"LLM provider   : {settings.llm_provider} / {settings.active_llm_model} (configured={settings.is_llm_configured})")

    for warn in settings.config_warnings():
        print(f"  [WARN] {warn}")

    print("\nStatus:", "READY" if ok else "INCOMPLETE")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
