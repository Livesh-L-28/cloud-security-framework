# Evaluation Metric Integrity Report (Phase 4)

## 1. Root Cause of `Recall@5 > Hit@5`
In `evaluation/runners/rag_evaluator.py`, `_score_list(retrieved_ids, relevant)` previously returned `r@5 = 1.0` and `hit@5 = 0.0` when `relevant == set()` (out-of-KB queries). Because `retrieval_eval.jsonl` contains 6 out-of-KB queries (out of 60) and `held_out_retrieval_eval.jsonl` contains 6 out-of-KB queries (out of 30), averaging `r@5 = 1.0` and `hit@5 = 0.0` over all queries inflated `Recall@5` above `Hit@5`.

## 2. Fix Applied
- Updated `_score_list()` in `evaluation/runners/rag_evaluator.py` to raise `ValueError` when `relevant` is empty.
- Updated `evaluate_dataset()` in `evaluation/runners/rag_evaluator.py` to count `out_of_kb_queries` separately and exclude them from IR metric averaging.
- Added deterministic unit tests in `tests/test_rag_metrics.py` (`2 passed`).
- Preserved original `evaluation/reports/` untouched and wrote recomputed results to `evaluation/reports/phase4/`.

## 3. Recomputed Results (`Recall@5 <= Hit@5` Verified)

### 60-Query Dataset (`54` in-KB, `6` out-of-KB)
| Configuration | MRR | Recall@5 | Hit@5 | nDCG@5 | Mean Latency (ms) |
|---|---:|---:|---:|---:|---:|
| A_faiss | 0.9290 | 0.7593 | 1.0000 | 0.7498 | 7.87 |
| B_bm25 | 0.9444 | 0.7037 | 1.0000 | 0.7291 | 0.15 |
| C_hybrid_rrf | 0.9444 | 0.8704 | 1.0000 | 0.8269 | 8.10 |
| D_hybrid_rerank | 0.9414 | 0.7870 | 1.0000 | 0.7862 | 111.49 |

### 30-Query Held-Out Dataset (`24` in-KB, `6` out-of-KB)
| Configuration | MRR | Recall@5 | Hit@5 | nDCG@5 | Mean Latency (ms) |
|---|---:|---:|---:|---:|---:|
| A_faiss | 0.8194 | 0.7639 | 0.9167 | 0.7056 | 7.51 |
| B_bm25 | 0.7757 | 0.7431 | 0.9583 | 0.6718 | 0.14 |
| C_hybrid_rrf | 0.8312 | 0.7847 | 0.9583 | 0.7217 | 7.71 |
| D_hybrid_rerank | 0.8681 | 0.7847 | 0.9583 | 0.7402 | 170.44 |
