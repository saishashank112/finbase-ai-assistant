# 5-Minute Interview Demonstration Guide

## Structure & Timing (5:00 Total)

| Time | Segment | Key Talking Points |
|---|---|---|
| **0:00–0:35** | Problem & Goals | FinTech customer support demands grounded answers — hallucinating a charge, rate, or limit is unacceptable. Six supplied PDFs (152 pages) covering FDs/Wealth, UPI, Credit Cards, Savings, Personal Loans, and KYC. |
| **0:35–1:20** | System Architecture | Walk through `Ingestion → ChromaDB + BM25 → Hybrid RRF → Evidence Gate → LLM (Gemini/OpenAI abstraction) → Deterministic Citation Validator → React UI`. |
| **1:20–2:15** | Data Quality Discoveries (Standout Insight!) | Show the **Knowledge Base** page & `data_quality_report.json`: `■ → ₹` corrupted glyph fixes, **94 repeated boilerplate sections + 540 duplicate FAQs** clustered via template fingerprinting, missing ToC sections in 5 PDFs, wrong internal cross-refs (`sample_5` Sec 4.2 vs 6.2), and malformed values (`₹1,00,0`, `₹5,00,0`). |
| **2:15–3:00** | Chunking, Embeddings & Retrieval | Structure-aware chunking (atomic Markdown + linearized tables, atomic FAQs), local `BAAI/bge-small-en-v1.5` (384-d), model-version guard in ChromaDB, Hybrid BM25 + Dense + RRF preserving FinTech codes (`U69`, `15G`, `PL-MICRO`). |
| **3:00–3:50** | Live Application Demo | Run 4 crisp queries in the UI: (1) Personal loan foreclosure before/after 24 months → click citation drawer; (2) Follow-up *"What about part-prepayment?"*; (3) Malformed value *"What is the loan cancellation fee?"* → show ambiguity flag; (4) Out-of-KB *"Home loan interest rate"* → show safe abstention. |
| **3:50–4:35** | Evaluation & Trade-offs | Show **Evaluation Dashboard**: 54-question golden dataset, real Recall@3/5, Precision@K, MRR, ablation (dense vs bm25 vs hybrid), honest note on what requires live LLM key vs offline retrieval. Mention trade-offs (local embeddings vs API, canonical index vs index-all, SQLite vs Postgres). |
| **4:35–5:00** | What I'd Improve Next | Add LLM-as-judge faithfulness grading, Cross-Encoder latency optimization (ONNX), multi-tenant auth + Postgres/pgvector, scheduled re-ingestion pipeline, and human-in-the-loop anomaly review workflow. |

## Recommended Demo Questions (Verify Live Once API Key Is Added)
1. *"What is the foreclosure charge on a personal loan before and after 24 months?"* (Cites `sample_5.pdf` Sec 6.2 + Sec 21 GST)
2. *"What is the daily UPI limit?"* → Follow-up: *"What about the maximum number of transactions?"*
3. *"Compare FinBase Neo, Luxe, and Metal credit card fees and foreign currency markup."*
4. *"What is the loan cancellation fee within the cooling period?"* (Flags malformed `₹1,00,0` in `sample_5.pdf` Sec 21!)
5. *"Does FinBase offer cryptocurrency trading?"* (Cites explicit exclusion `sample_1.pdf` Sec 22)
6. *"What is the interest rate on a FinBase Home Loan?"* (Safe abstention)
