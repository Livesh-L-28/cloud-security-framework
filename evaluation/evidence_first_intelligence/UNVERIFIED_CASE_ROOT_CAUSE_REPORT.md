# Unverified Case Root-Cause Report

## Breakdown of 42 Unverified Answerable Cases (`fresh_60_eval.jsonl`)
- **Total Answerable**: 45 (`3` verified, `42` unverified)
- **By Status**:
  - `RETRY_EXHAUSTED`: **39/42**
  - `INSUFFICIENT_EVIDENCE`: **3/42**
- **By Category**:
  - `API`: 15/15 unverified
  - `AWS`: 12/15 unverified (3/15 verified)
  - `CORRELATED`: 10/10 unverified
  - `BENIGN`: 5/5 unverified

## Representative Failure Mechanisms Observed
1. **LLM-regenerated `observed_facts` hallucinations (`DBG-API`, `DBG-CORR`, `DBG-BENIGN`)**:
   - `DBG-API`: LLM hallucinated `public_access is false` when `public_access` was absent from `evidence`.
   - `DBG-CORR`: LLM emitted `account_id is null` and `principal is null` as observed facts, triggering `CONTRADICTED`.
   - `DBG-BENIGN`: LLM omitted `observed_facts` (`Required observed claims are missing.`).
2. **Summary / High-Impact wordings (`DBG-AWS`)**:
   - `summary` was verified against KB chunks rather than finding observations, and `potential_impact` used `"exploited"`, triggering `_HIGH_IMPACT` fail-closed rejection.

## Conclusion
The 39 `RETRY_EXHAUSTED` failures are overwhelmingly caused by asking `llama3.2:3b` to regenerate structured `observed_facts` and full multi-field JSON, rather than extracting `observed_facts` deterministically from `FindingInput`.
