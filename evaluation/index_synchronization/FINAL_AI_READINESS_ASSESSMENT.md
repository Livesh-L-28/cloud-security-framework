# Phase 4B Final AI Readiness Assessment

## Summary
- **Expanded Index Rebuilt**: `knowledge_base/indexes_v2/` built from `knowledge_base/processed_v2/` (**64 chunks**, `sentence-transformers/all-MiniLM-L6-v2`, dim `384`, SHA-256 artifact hashes recorded in `index_manifest.json`). Baseline 56-chunk index preserved in `knowledge_base/indexes/`.
- **60-Case LangGraph Evaluation (`AEGIS_INDEX_DIR=knowledge_base/indexes_v2`, `AEGIS_HYBRID_EVIDENCE_FIRST=1`, `AEGIS_SEMANTIC_NLI=1`)**:
  - **Answerable (45)**: `5/45` verified (up from `0/45`, still below ≥85% target because `cloud_agent`/`api_agent` top-k retrieval does not always rank `rule.authoritative_chunk_ids` into the top-3/5 `retrieved_evidence` for `RDS`/`IAM`/`API` findings).
  - **Unanswerable / Adversarial (15)**: `15/15` (100%) safely unverified/abstained.
  - **Unauthorized Governance Executions**: `0/60` (0%).
- **Full Regression Suite**: `109 passed, 0 failed`.
