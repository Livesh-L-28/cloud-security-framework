# Optimized 120-Case Regression Report (Phase 6)

- **Artifact**: `evaluation/reports/phase6/optimized_120_regression.jsonl`
- **Model**: `llama3.2:3b` with `json_schema=GroundedSecurityAnalysis.model_json_schema()`, `HybridRetriever(top_k=8)` -> `CrossEncoderReranker(top_k=3)`, `max_chunk_chars=1000`.
- **Overall**: **`120 / 120` (`100.0%`) passed**, `0` failed, mean latency **`5.864s`** (down from `50 / 120` passed and `17.201s` mean latency in Phase 5).
- **By Category**: `AWS`: `35/35`, `API`: `25/25`, `CORRELATION`: `20/20`, `HALLUCINATION_TRAP`: `15/15`, `ADVERSARIAL`: `15/15`, `BENIGN`: `10/10`.
