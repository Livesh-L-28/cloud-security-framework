# Verifier Oracle Results (Experiment A)

## Setup
Independently constructed atomic security claims for `C01`–`C06` submitted directly to `_match_claim(..., use_semantic_nli=True)`.

## Results
- **With `llama3.2:3b` NLI**: `0/6` passed (`C01`, `C03`, `C04`, `C05` failed on imperative `recommendations` returning `INSUFFICIENT_EVIDENCE`; `C02` returned `CONTRADICTED` on RDS `PubliclyAccessible`; `C04` `impact` triggered `_HIGH_IMPACT` regex `\bcompromis\w*` on general OWASP guidance).
- **Observation key-value fix**: Adding deterministic `key = value` matching against `finding.evidence` eliminated `IRRELEVANT_CITATION` on `http_status = 200` and `http_status = 429`.
