# Fail-closed verification

The original graph replay reproduced verified fallbacks for S03, S05 and S07. All exhausted finding-ID validation, then the verification node evaluated fallback prose as though it were the original LLM response. Insufficient claims could leave the issue list empty. Positive verification reduced to the absence of issues.

Each finding now has a server-owned lifecycle. The graph starts PENDING, inference is RUNNING, and parsed completions enter COMPLETED_UNVERIFIED. The verifier can produce VERIFIED, INSUFFICIENT_EVIDENCE, FAILED or RETRY_EXHAUSTED. Only semantic rejections that still have retry budget can reenter investigation. Exceptions and exhausted output validation remain terminal. Sibling outcomes use their own scoped retrieval and status.

All three recorded fallbacks replayed as RETRY_EXHAUSTED and created zero approval requirements. PostgreSQL and SQLite persist the same terminal status returned by the API. The dashboard renders that value. Migration 0003 marks historical analyses unverified for re-evaluation and does not modify any audit event. A prior pending review cannot be approved when the latest analysis is unverified.
