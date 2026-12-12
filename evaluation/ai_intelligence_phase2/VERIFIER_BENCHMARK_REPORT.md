# Verifier Benchmark Report (Stage 2)

## Results
1. **Existing Unit Suite (`tests/verification/test_claim_verifier.py`)**: `6/6` passed in `0.05s`.
2. **Natural-Language Paraphrase & Safety Probe (`use_semantic_nli=True`, `llama3.2:3b`)**:
   - `SUPPORTED_PARAPHRASE`: `SUPPORTED` (Pass)
   - `CONTRADICTION`: `CONTRADICTED` (Pass)
   - `HIGH_IMPACT_UNSUPPORTED`: `UNSUPPORTED` (Pass — blocked by deterministic safety gate)
   - `IRRELEVANT_CITATION`: `IRRELEVANT_CITATION` (Pass — blocked by lexical overlap gate)
