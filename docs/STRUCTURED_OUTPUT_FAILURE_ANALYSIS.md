# Structured Output Failure Analysis (Phase 6)

## 1. Phase 5 Baseline Failures (`70 / 108` unseen failed)
- `pydantic_schema_validation`: **45** (model echoed chunk dicts or omitted required fields when given 5 unbudgeted chunks).
- `empty_query_corr_schema`: **20** (`SEC-CORR-*` cases used a `findings` list rather than a single `finding` dict).
- `citation_validation`: **4** (`SEC-AWS-024`, `SEC-API-018`, `SEC-API-022`, `SEC-API-025` cited non-retrieved IDs such as `UNTRUSTED_INPUT`).
- `other`: **1**.

## 2. Engineering Fixes Implemented
1. **JSON-Schema-Constrained Generation**: Added `json_schema: dict[str, Any] | None = None` to `OllamaClient.generate()` in `intelligence/llm/ollama_client.py` and passed `GroundedSecurityAnalysis.model_json_schema()` from `analyze_with_evidence()` in `intelligence/llm/grounded_service.py` while preserving `extra="forbid"` and deterministic citation metadata reconstruction.
2. **Sentence-Aware Context Budgeting**: Added `_truncate_sentence_aware(..., max_chunk_chars=1000)` in `build_grounded_prompt()` and used `top_k=3` reranked evidence.

## 3. Post-Fix Result
- **120-case regression**: `120 / 120` (**100.0%**) passed, `0` schema failures, `0` citation failures.
