# Final Architecture Decision (Phase 3C)

## Diagnosis
Experiments A and B proved that **zero-shot LLM NLI (`llama3.2:3b` and `gemma4:12b`)** rejects valid imperative `recommendations` and general security `impact` statements (`0/6` on oracle claims), preventing the 5/6 development gate from passing.

## Bounded Architecture Decision
Select **Option C: Hybrid Evidence-First + Finding-Type-Specific Security Rules + RAG + Bounded LLM Explanation**:
1. **Deterministic Evidence Registry & Fact Extraction** (`intelligence/llm/evidence_first.py`) for all `observed_facts`.
2. **Finding-Type-Specific Security Rules** for supported finding types (`PUBLIC_EXPOSURE`, `BOLA`, `BROKEN_AUTH`, `OVERPRIVILEGED_ROLE`, `RATE_LIMIT`) paired with authoritative KB citations.
3. **Bounded LLM (`llama3.2:3b`)** for concise `summary` and incident explanation, with fail-closed governance preserved.

Per Section 10, Phase 4 is held until the finding-type-specific hybrid rules are implemented and pass the 10-case development gate.
