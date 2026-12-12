# Independent Verifier Oracle Evaluation (Section 7)

## Root Cause of 0/40 and 0/10 Verification Acceptance
Inspection of `intelligence/verification/claim_verifier.py` (`_match_claim`, lines 88–115) reveals why **0/40** reranked outputs and **0/10** smoke investigations were verified:
1. **Non-observed / General Security Claims**:
   - Lines 99–106 require `normalized == _normalize(chunk.content)` — an **exact whole-passage quotation** of an entire chunk. Any paraphrase, summary, or partial quote is classified as `UNSUPPORTED`.
2. **Observed Facts**:
   - `_match_claim` only accepts `_BOOLEAN.fullmatch(text)` (e.g., `public_access = true`), `_PUBLIC.fullmatch(text)`, or `normalized == _normalize(finding.description)` (exact match to `finding.description`).

## Measured Performance
- **Synthetic Exact-String Fixture Grid (`claims_after.json`, 170 pairs)**:
  - 40/40 `SUPPORTED` accepted, 0/130 negatives falsely accepted (Precision = 1.0, Recall = 1.0 on exact-string fixtures).
- **Natural-Language Paraphrases (`archive_claim_review.json` & `ablation_post_verification.jsonl`)**:
  - **0/17** human-supported natural-language paraphrases accepted.
  - **0/40** reranked ablation outputs accepted.
  - **0/10** smoke investigations accepted.
