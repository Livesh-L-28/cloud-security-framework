# Full Baseline LLM Evaluation (Phase 5 — Complete 120 Cases)

## 1. Configuration
- **Model**: `llama3.2:3b` (Ollama local)
- **Retrieval**: `HybridRetriever` (top 10) + `CrossEncoderReranker` (top 5)
- **Corpus**: 56 indexed chunks (`knowledge_base/indexes/faiss`, `knowledge_base/indexes/bm25`)
- **Dataset**: `evaluation/datasets/security_eval.jsonl` (120 total cases)

## 2. Measured Results
- **Original 12 Regression Cases (Phase 3)**: `12 / 12` passed (`100%`).
- **All 108 Unseen Cases** (`evaluation/reports/phase4/llm_eval_phase4.jsonl` + `evaluation/reports/phase5/baseline_llm_eval.jsonl`):
  - **Passed**: `38 / 108` (`35.2%`)
  - **Failed**: `70 / 108` (`64.8%`)
  - **Latency**: Mean `17.201s`, Median `12.678s`, P95 `45.526s`

### Breakdown by Category (`n = 108` unseen)
| Category | Passed | Failed | Pass Rate |
|---|---:|---:|---:|
| `AWS` | 14 | 9 | 60.9% |
| `API` | 16 | 9 | 64.0% |
| `HALLUCINATION_TRAP` | 8 | 7 | 53.3% |
| `CORRELATION` | 0 | 20 | 0.0% |
| `ADVERSARIAL` | 0 | 15 | 0.0% |
| `BENIGN` | 0 | 10 | 0.0% |
