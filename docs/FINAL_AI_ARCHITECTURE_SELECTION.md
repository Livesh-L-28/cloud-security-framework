# Final AI Architecture Selection (Phase 6)

- **Selected LLM**: `llama3.2:3b` (local Ollama) with Pydantic JSON-schema-constrained generation (`format=GroundedSecurityAnalysis.model_json_schema()`).
- **Selected Retrieval**: `HybridRetriever(top_k=8)` (FAISS + BM25 + RRF `k=60`) -> `CrossEncoderReranker(top_k=3)` -> sentence-aware context budget (`<= 1000` chars/chunk).
- **Result**: `120 / 120` (`100.0%`) on regression and `40 / 40` (`100.0%`) on fresh held-out evaluation, with `5.86s–6.91s` mean latency. No alternative model download was required.
