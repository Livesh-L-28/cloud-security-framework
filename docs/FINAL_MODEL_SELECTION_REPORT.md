# Final Model Selection Report (Phase 5)

## 1. Baseline Model Evaluation
- **Model**: `llama3.2:3b` (local Ollama, Apple Silicon M1 Pro 16 GB RAM).
- **Regression Baseline**: `12 / 12` passed.
- **Unseen Baseline (`n = 29`)**: `19 / 29` passed (`65.5%`), mean latency `17.914s` (Phase 4 batch) / `20.828s` (Phase 5 batch).
- **Oracle Evidence (`n = 3` failed cases)**: `3 / 3` (`100%`) passed, mean latency `4.342s`.

## 2. Recommendation
- Retain `llama3.2:3b` as the local baseline model for 16 GB Apple Silicon hardware, paired with concise evidence chunking (e.g., `<= 1000` chars per chunk or `top_k=3`) to eliminate context-overload schema failures.
- Alternative models (`qwen2.5:3b`, `qwen3:4b`, `gemma3:4b`) were not downloaded or benchmarked in this session.
- **Production Readiness**: Not claimed; browser E2E and Docker/PostgreSQL runtime remain blocked in this environment.
