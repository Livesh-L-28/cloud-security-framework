# Response Assembly Oracle Results (Experiment B)

## Setup
Independently constructed `CompactReasoningOutput` objects passed through `EvidenceRegistry.build` -> `assemble_grounded_analysis` -> `verify_analysis_claims(..., use_semantic_nli=True)`.

## Results
- Caught and fixed missing `approval_required` field in `assemble_grounded_analysis`.
- **With `llama3.2:3b` NLI**: `0/6` passed (blocked by NLI `INSUFFICIENT_EVIDENCE` on `recommendations` and `_HIGH_IMPACT` on `C04`).
- **With `gemma4:12b` NLI**: `0/6` passed (same `INSUFFICIENT_EVIDENCE` on `recommendations` and `impact`).
