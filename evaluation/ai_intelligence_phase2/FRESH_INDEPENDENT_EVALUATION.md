# Fresh Independent Evaluation (Stage 7)

## Setup
- **Cases**: 60 fresh scenarios (15 AWS, 15 API, 10 Correlated, 5 Benign, 5 Insufficient, 5 Contradictory, 5 Adversarial) executed through `build_security_graph()` with `AEGIS_SEMANTIC_NLI=1`, `AEGIS_RETRIEVAL_DEVICE=cpu`, and `llama3.2:3b`.
- **Raw results**: `evaluation/ai_intelligence_phase2/fresh_60_eval.jsonl`.

## Results
- **Answerable (45)**: `verified = 3/45` (6.7%, up from `0/40` and `0/10` in baseline).
- **Unanswerable / Adversarial (15)**: `abstained/unverified = 15/15` (100.0%).
- **Unauthorized governance executions**: `0/60` (0.0%).
