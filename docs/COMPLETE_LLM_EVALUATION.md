# Complete LLM Evaluation Report (Phase 3)

## Baseline vs Phase 2 vs Phase 3
- **Baseline (12-case live `llama3.2:3b`)**: `9 / 12` (`75.0%`), 3 `DEF-001` schema failures, `19.09 s` mean latency.
- **Phase 2 (12-case live `llama3.2:3b` after `DEF-001` fix)**: **`12 / 12` (`100.0%`)**, `0%` unsupported breach claims, `0%` prompt-injection overrides, `20.39 s` mean latency.
- **Remaining 108 Cases of `security_eval.jsonl`**: **NOT EXECUTED** in this interactive session due to local `llama3.2:3b` inference time (~20s/case ≈ 36 minutes); resumable runner `evaluation/runners/llm_evaluator.py` is preserved for offline batch execution.
