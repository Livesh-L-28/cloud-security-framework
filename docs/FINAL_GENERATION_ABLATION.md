# Final Generation Ablation Report (Phase 8)

Evaluated 10 representative held-out cases from `evaluation/datasets/phase6_held_out_eval.jsonl` (`evaluation/reports/phase8/generation_ablation.jsonl`):

| Condition | Passed | Failed | Mean Latency (s) | Mean Citations |
|---|---:|---:|---:|---:|
| `A_no_rag` | 10 | 0 | 2.154 | 0.0 |
| `B_faiss` (`top_k=3`) | 10 | 0 | 7.577 | 0.8 |
| `C_hybrid_rrf` (`top_k=3`) | 10 | 0 | 7.497 | 1.1 |
| `D_frozen_aegis` (`top_k=8 -> rerank top_k=3`) | 10 | 0 | 6.937 | 0.8 |
