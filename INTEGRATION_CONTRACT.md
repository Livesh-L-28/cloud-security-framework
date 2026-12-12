# AEGIS Member 3 Integration Contract (`FindingInput`)

## Required Environment Variables
```bash
export AEGIS_INDEX_DIR=knowledge_base/indexes_v2
export AEGIS_PROCESSED_DIR=knowledge_base/processed_v2
export AEGIS_HYBRID_EVIDENCE_FIRST=1
export AEGIS_SEMANTIC_NLI=1
export OMP_NUM_THREADS=1
export AEGIS_RETRIEVAL_DEVICE=cpu
```

## Normalized Input Schema (`intelligence/llm/response_schema.py`)
- `finding_id` (str, required)
- `source` (`"AWS"` | `"API"`, required)
- `resource_id` (str, required)
- `resource_type` (str, required, e.g. `"S3"`, `"RDS"`, `"IAM"`, `"REST_ENDPOINT"`)
- `finding_type` (str, required, e.g. `"PUBLIC_EXPOSURE"`, `"OVERPRIVILEGED_ROLE"`, `"BOLA"`, `"BROKEN_AUTH"`, `"RATE_LIMIT"`)
- `severity` (`"LOW"` | `"MEDIUM"` | `"HIGH"` | `"CRITICAL"`, required)
- `description` (str, required)
- `confidence` (float 0.0–1.0, required)
- `timestamp` (ISO-8601 datetime, required)
- `evidence` (dict, optional, defaults to `{}`). Note: for cross-source principal correlation, `correlate_findings` reads `evidence["principal"]` (or `iam_principal` / `client_id`).
- `is_synthetic` (bool, optional, defaults to `false`)
