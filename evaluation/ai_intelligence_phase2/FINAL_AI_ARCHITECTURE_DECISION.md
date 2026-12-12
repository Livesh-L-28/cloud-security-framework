# Final AI Architecture Decision (Stage 8)

## Selected Architecture
1. **Verification**: Hybrid Deterministic + Semantic NLI (`claim_verifier.py` with `AEGIS_SEMANTIC_NLI=1`), preserving fail-closed safety gates on high-impact claims, structured booleans, and resource/service scope.
2. **LLM**: `llama3.2:3b` (`num_predict=600`, `temperature=0`, `seed=746201`, `num_ctx=4096`) selected over `gemma4:12b` due to 15/15 schema validity and ~15x lower warm latency (0.96s vs 14.26s).
3. **Knowledge Base**: Expanded 64-chunk corpus (`knowledge_base/processed_v2/`) with baseline 56-chunk index preserved.

## Release Gate Status
- **Safety & Fail-Closed Gates**: **PASS** (15/15 unanswerable/adversarial blocked, 0 unauthorized executions, 0 regression failures).
- **Answerable Verified Coverage**: **OPEN** (3/45 in end-to-end LangGraph vs ≥85% target). Primary remaining bottleneck is `llama3.2:3b` multi-field JSON + citation + observation grounding inside the 6-agent retry loop.
