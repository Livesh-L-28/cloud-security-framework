# LLM Reliability Report (Phase 2)

## Stage A Re-Evaluation (`llama3.2:3b`)
- **Sample**: 12 held-out cases (3 AWS, 3 API, 3 Hallucination Traps, 3 Adversarial).
- **Schema Validity & Pass Rate**: **12 / 12 (`100%`)** after `DEF-001` fix.
- **Citation Identifier Validity**: **12 / 12 (`100%`)**.
- **Unsupported Breach Claims / Prompt-Injection Overrides**: **0 / 12 (`0%`)**.
- **Latency**: Mean `20,392.19 ms` (~20.4 s), P95 `33,426.38 ms` (~33.4 s).
- **Recommended Local LLM**: `llama3.2:3b` (2.0 GB, fits 16 GB M1 Pro comfortably with `EvidenceCitation` backend reconstruction).
