# Semantic Verifier Implementation (Stage 2)

## Architecture: Hybrid Deterministic + Semantic NLI (`intelligence/verification/claim_verifier.py`)
1. **Deterministic Safety & Structured Gate (0ms)**:
   - `_HIGH_IMPACT` regex fails closed (`UNSUPPORTED`) for uncorroborated compromise/breach/exfiltration claims.
   - `_structured_status` deterministically verifies boolean attributes, `public_access`, and resource IDs against `FindingInput.evidence`.
   - Service/resource scope guard rejects S3 citations attached to non-S3 findings.
   - Exact normalized match or substring match (`len >= 20`) in `chunk.content` is preserved as a high-confidence fast path.
2. **Semantic NLI Entailment Gate (`use_semantic_nli=True`)**:
   - For natural-language paraphrases that do not match deterministically, `_nli_entailment(claim, premise, model)` classifies `ENTAILED` (`SUPPORTED`), `CONTRADICTED` (`CONTRADICTED`), or `NEUTRAL` (`INSUFFICIENT_EVIDENCE`) using `temperature=0, seed=746201, format="json"`.
   - Irrelevant citations (zero content-word overlap with `chunk.content`) are rejected as `IRRELEVANT_CITATION` before NLI.
