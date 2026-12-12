# Defect Remediation Report (Phase 2)

## DEF-001 — `EvidenceCitation` Strictness Failure
- **Severity**: P1
- **Root Cause**: `build_grounded_prompt()` included `"content"` inside `<RETRIEVED_EVIDENCE>` objects, and `llama3.2:3b` copied `"content"` into `evidence_citations[i]`, which failed `EvidenceCitation(extra="forbid")`.
- **Fix Implemented**: In [grounded_service.py](file:///Users/livesh/cloud_security/intelligence/llm/grounded_service.py), `analyze_with_evidence()` now validates that every `chunk_id` exists in `valid_chunk_ids` first, and then reconstructs `EvidenceCitation` metadata (`document_id`, `document_title`, `source_url`, `section`, `page_number`) deterministically from the trusted backend `evidence_by_id[chunk_id]` without weakening `extra="forbid"`.
- **Regression Test**: `test_def001_reconstructs_trusted_citation_and_strips_copied_content` in [test_grounded_service.py](file:///Users/livesh/cloud_security/tests/test_grounded_service.py).
- **Before vs After (Stage A 12-Case Live Llama 3.2 3B)**:
  - **Before**: `9 / 12` (`75.0%`), 3 failed (`SEC-API-003`, `SEC-ADV-002`, `SEC-ADV-003`)
  - **After**: **`12 / 12` (`100.0%`)**, 0 failed (`evaluation/reports/phase2/llm_responses_phase2.jsonl`)
