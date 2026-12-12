# Final AI Ablation Report (Phase 4)

## 1. Retrieval Ablation (Corrected Metrics)
On the 30-query held-out dataset (`24` in-KB queries):
- **A_faiss**: MRR `0.8194`, Recall@5 `0.7639`, Hit@5 `0.9167`, nDCG@5 `0.7056`, Latency `7.51 ms`
- **B_bm25**: MRR `0.7757`, Recall@5 `0.7431`, Hit@5 `0.9583`, nDCG@5 `0.6718`, Latency `0.14 ms`
- **C_hybrid_rrf**: MRR `0.8312`, Recall@5 `0.7847`, Hit@5 `0.9583`, nDCG@5 `0.7217`, Latency `7.71 ms`
- **D_hybrid_rerank**: MRR `0.8681`, Recall@5 `0.7847`, Hit@5 `0.9583`, nDCG@5 `0.7402`, Latency `170.44 ms`

**Finding**: `D_hybrid_rerank` achieves the highest MRR (`0.8681`) and nDCG@5 (`0.7402`) on unseen queries, while `C_hybrid_rrf` achieves the same Recall@5 (`0.7847`) and Hit@5 (`0.9583`) at `7.71 ms` latency.

## 2. Live Grounded Generation
- Live `llama3.2:3b` with `HybridRetriever` + `CrossEncoderReranker` + `analyze_with_evidence()` achieved **7/10** pass rate on unseen cases (`SEC-AWS-013`..`022`) with `17.914s` mean latency.
