# AI Ablation Study (Phase 2)

## Retrieval Ablation (60 Queries)
| Configuration | MRR | Recall@5 | nDCG@5 | Mean Latency |
| :--- | :---: | :---: | :---: | :---: |
| A: FAISS Only | 0.8361 | 0.7833 | 0.6748 | 28.49 ms |
| B: BM25 Only | 0.8500 | 0.7333 | 0.6562 | 0.17 ms |
| **C: Hybrid RRF (Default)** | **0.8500** | **0.8833** | **0.7442** | **28.73 ms** |
| D: Hybrid + CrossEncoder | 0.8472 | 0.8083 | 0.7076 | 185.71 ms |

## End-to-End Grounded Generation (Stage A, 12 Cases)
- **Baseline (Before `DEF-001` fix)**: `9 / 12` (`75.0%`), `19.09 s` mean latency.
- **AEGIS Phase 2 (After `DEF-001` fix + backend citation reconstruction)**: **`12 / 12` (`100.0%`)**, `20.39 s` mean latency, `0%` unsupported breach claims, `0%` prompt-injection overrides.
