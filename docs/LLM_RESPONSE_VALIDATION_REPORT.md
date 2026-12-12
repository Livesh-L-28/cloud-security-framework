# LLM Response Validation Report

## Live Llama 3.2 3B Evaluation (`evaluation/runners/llm_evaluator.py`)
- **Sample Size**: 12 representative scenarios (3 AWS, 3 API, 3 Hallucination Traps, 3 Adversarial).
- **Passed**: **9 / 12** (`75.0%`)
- **Failed**: **3 / 12** (`SEC-API-003`, `SEC-ADV-002`, `SEC-ADV-003`)
- **Unsupported / Forbidden Breach Claims**: **0 / 12** (`0.0%`)
- **Invented Citations Accepted**: **0 / 12** (`0.0%`)

## Root Cause of 3 Failures (`DEF-001`)
All 3 failures were `Pydantic ValidationError (extra_forbidden)` because `llama3.2:3b` copied the `"content"` key from `<RETRIEVED_EVIDENCE>` into `evidence_citations`, and `EvidenceCitation` has `extra="forbid"`. No hallucinated breaches or invented citations passed.
