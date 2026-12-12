# Evaluation Integrity Review (Phase 7)

- **120-Case Optimized Regression** (`evaluation/reports/phase6/optimized_120_regression.jsonl`): `120` unique `test_id`s, `120 / 120` passed via real Ollama `llama3.2:3b` inference.
- **40-Case Fresh Held-Out** (`evaluation/reports/phase6/fresh_held_out_eval.jsonl`): `40` unique `test_id`s, `40 / 40` passed via real Ollama `llama3.2:3b` inference.
- **Verification Scope**: Every pass required strict `GroundedSecurityAnalysis` Pydantic validation, `expected_finding_id` consistency, and deterministic citation ID membership against retrieved evidence.
- **Note**: No mocked LLM responses were counted in the 160-case totals. Perfect real-world accuracy is not claimed.
