# Evaluation Methodology

## Dataset (`backend/data/evaluation/golden_dataset.json`)
54 manually verified test cases grounded directly in `sample_1.pdf` through `sample_6.pdf`:
- `direct_factual` (12) — 2 per document
- `numerical_table` (10) — slabs, rates, fee schedules, SLA matrix rows
- `policy_exception` (8) — lock-ins, caps, liability rules, OVD requirements
- `multi_section` (6) — comparisons & multi-section answers
- `follow_up` (6) — 3 two-turn contextual follow-up sequences
- `ambiguous_conflict` (5) — malformed values (`₹1,00,0`, `₹5,00,0`), conflicting ranges, missing Silver terms, wrong internal cross-refs
- `explicit_exclusion` (3) — crypto trading, agricultural loans, intraday tips
- `out_of_kb` (4) — home loan, NRI account, personal account access, car loan

## Metrics
- **Retrieval:** `Recall@3`, `Recall@5`, `Precision@3`, `Precision@5`, `MRR` (exact doc + true body section match).
- **Generation (`--mode full`):** Key-fact answer correctness, numeric/lexical groundedness against cited excerpts, citation accuracy, abstention/ambiguity warning accuracy.
- **System:** Retrieval latency (avg/p95 ms), total latency, error rate, token usage, estimated USD cost.

## Running Reproducible Benchmarks
```bash
# Offline retrieval benchmark (no LLM API key required)
python scripts/evaluate_rag.py --mode retrieval

# Compare dense vs bm25 vs hybrid vs hybrid+rerank
python scripts/evaluate_rag.py --ablate

# Full end-to-end RAG evaluation (requires GEMINI_API_KEY or OPENAI_API_KEY in backend/.env)
python scripts/evaluate_rag.py --mode full
```

All actual results are saved under `backend/data/evaluation/results/` and SQLite, and rendered verbatim on the Evaluation Dashboard page.

## Measured Retrieval Ablation (54-Question Golden Set, 142 Canonical Chunks)

| Strategy | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR | P95 Latency |
|---|---:|---:|---:|---:|---:|---:|
| Dense only (`BAAI/bge-small-en-v1.5`) | 91.0% | 98.0% | 38.0% | 29.2% | 0.653 | 111.4 ms |
| BM25 only (FinTech tokenizer) | 98.0% | 100.0% | 42.7% | 32.0% | 0.880 | 1.85 ms |
| **Hybrid (Dense + BM25 + RRF — default)** | **98.0%** | 98.0% | **50.7%** | **34.8%** | **0.980** | 111.1 ms |

### Key Diagnostic Findings
- **Hybrid RRF delivers +0.327 MRR over Dense-only** and +33% Precision@3 by combining semantic recall with exact FinTech code matching (`U69`, `15G`, `PL-MICRO`, `T+2`, `₹` amounts).
- **Single retrieval miss (`EV-044`):** `sample_4.pdf` Section 4 (`SAV-OPS-403` Contactless Tap `₹5,00,0`) sits in an `ops_standard_canonical` table (weight `0.94`), so higher-weighted `core_policy` (`1.08`) and `fee_schedule` (`1.10`) chunks outranked it in top-5 under Hybrid (BM25-only hit it!).
- **Why similarity ≠ answerability (`EV-051`–`EV-054`):** Close-domain out-of-KB queries like *Home Loan interest rate* hit `0.83` cosine similarity against *Personal Loan* interest-rate chunks. Therefore abstention combines deterministic account-access checks (`EV-053`), relevance thresholds, and strict LLM grounding instructions (validated in `mode=full`).
