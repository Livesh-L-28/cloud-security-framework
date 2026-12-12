# AI Reliability Optimization (Phase 5)

## 1. Key Findings
- **RAG Metric Integrity**: Fixed `Recall@5 > Hit@5` bug in `evaluation/runners/rag_evaluator.py` by excluding empty-relevance out-of-KB queries from IR averaging (`tests/test_rag_metrics.py`: `2 passed`).
- **Retrieval Quality**: On the 30-query held-out dataset (`24` in-KB), `Hybrid RRF + CrossEncoder` achieves the highest MRR (`0.8681`) and nDCG@5 (`0.7402`) with `Hit@5 = 0.9583` (`170.44 ms` mean latency).
- **Generation Bottleneck**: Oracle evidence testing (`3/3` pass rate vs `0/3` with 5 long RAG chunks) demonstrates that reducing per-chunk context length / top-k evidence tokens is the highest-leverage optimization for `llama3.2:3b` schema reliability.
