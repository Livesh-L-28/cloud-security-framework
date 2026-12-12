# Live Llama 3.2 3B Evaluation Report (Phase 4)

## 1. Execution Scope
- **Dataset**: `evaluation/datasets/security_eval.jsonl` (120 total cases).
- **Regression Baseline (Phase 3)**: Original 12 cases passed after DEF-001 remediation.
- **Phase 4 Unseen Batch**: Executed 10 unseen cases (`SEC-AWS-013` through `SEC-AWS-022`) against live `llama3.2:3b` via Ollama using `HybridRetriever` (top 10) -> `CrossEncoderReranker` (top 5) -> `analyze_with_evidence()`.
- **Incremental Output**: `evaluation/reports/phase4/llm_eval_phase4.jsonl`
- **Remaining Cases**: 98 cases (`SEC-AWS-023` onward) remain pending for full 120-case completion.

## 2. Measured Results (Unseen Batch, `n = 10`)
- **Passed**: 7 / 10 (`SEC-AWS-013`, `014`, `015`, `016`, `017`, `020`, `022`)
- **Failed**: 3 / 10 (`SEC-AWS-018`, `019`, `021`)
- **Mean Latency**: 17.914s per case
