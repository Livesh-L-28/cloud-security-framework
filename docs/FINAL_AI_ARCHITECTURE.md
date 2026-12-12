# Final AI Architecture (Frozen Baseline)

- **LLM**: `llama3.2:3b` via local Ollama (`http://localhost:11434`)
- **Structured Output**: JSON-schema-constrained generation (`json_schema=GroundedSecurityAnalysis.model_json_schema()`) with `extra="forbid"`
- **Retrieval**: `HybridRetriever(top_k=8)` combining FAISS (`IndexFlatIP`, 384-dim `all-MiniLM-L6-v2`) and BM25 (`rank-bm25`) via Reciprocal Rank Fusion (`k=60`)
- **Reranking**: `CrossEncoderReranker` (`cross-encoder/ms-marco-MiniLM-L-6-v2`, `top_k=3`)
- **Context Budgeting**: Sentence-aware chunk truncation (`max_chunk_chars=1000`)
- **Query Builders**: Single-finding (`FindingInput` / `str`) and multi-finding (`build_correlation_query`)
- **Trust & Governance**: Deterministic citation metadata reconstruction, claim verification, adaptive governance, human-in-the-loop approval, and SHA-256 hash-chained audit logging.
