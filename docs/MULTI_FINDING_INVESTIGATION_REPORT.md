# Multi-Finding Investigation Report (Phase 6)

## 1. Root Cause of 20 Correlation Failures
In Phase 5, `SEC-CORR-001`..`020` in `evaluation/datasets/security_eval.jsonl` stored a `findings` list rather than a single `finding` dict, causing the evaluation runner to pass an empty string `""` and trigger `ValueError("Query cannot be empty.")`.

## 2. Fix Implemented
Added `build_correlation_query(findings: list[dict]) -> str` in `intelligence/llm/grounded_service.py`, preserving `finding_id`, `source`, `resource_id`, and `description` without inventing missing fields.

## 3. Verification
- **120-case regression (`CORRELATION` category)**: `20 / 20` (**100.0%**) passed.
- **40-case fresh held-out (`CORRELATION` category)**: `5 / 5` (**100.0%**) passed.
