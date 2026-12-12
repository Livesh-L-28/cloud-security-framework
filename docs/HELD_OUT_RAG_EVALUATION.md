# Held-Out RAG Evaluation Report (Phase 3)

## Dataset Audit
The original 60-query dataset (`retrieval_eval.jsonl`) repeated 10 base templates with `(variant i)` suffixes. In Phase 3, we created **30 genuinely distinct held-out queries** (`evaluation/datasets/held_out_retrieval_eval.jsonl`) covering S3, IAM Access Analyzer, Bucket Policies, OWASP API1–10, NIST CSF, and 6 out-of-KB queries.

## Measured Held-Out Results (`evaluation/reports/phase3/held_out_rag.json`)
| Configuration | MRR | Recall@5 | nDCG@5 | Hit@5 | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| A: FAISS Only | 0.6556 | 0.8111 | 0.5645 | 0.7333 | 22.03 |
| B: BM25 Only | 0.6206 | 0.7944 | 0.5374 | 0.7667 | 0.14 |
| **C: Hybrid RRF (Default)** | **0.6650** | **0.8278** | **0.5774** | **0.7667** | **22.24** |
| D: Hybrid + CrossEncoder | 0.6944 | 0.8278 | 0.5922 | 0.7667 | 226.50 |

**Conclusion**: Hybrid RRF (`C`) remains the best latency/quality default (`22.24 ms`, `Recall@5=0.8278`), while CrossEncoder (`D`) slightly improves `MRR` (`0.6944`) on unseen queries at `10x` the latency (`226.50 ms`).
