# LLM Failure Root Cause Analysis (Phase 5 — All 70 Unseen Failures)

## 1. Failure Breakdown (`70 / 108` unseen cases)
| Error Category | Count | Root Cause |
|---|---:|---|
| `pydantic_schema_validation` | 45 | **Structured response failure** + **Context overload**: `llama3.2:3b` echoed retrieved chunk dicts or omitted required fields when given 5 long RAG chunks (max `4995` chars). |
| `empty_query_corr_schema` | 20 | **Evaluation implementation defect**: `SEC-CORR-001`..`020` use a `findings` list rather than a single `finding` dict, producing an empty query string. |
| `citation_validation` | 4 | **Citation failure**: Model returned a chunk ID not present in the retrieved evidence set. |
| `other` | 1 | Miscellaneous runtime/parsing error. |
