# Testing & Evaluation

## Automated Test Coverage
- **Unit & Integration Suite (`PYTHONPATH=. pytest -m "not integration" -v`)**: Tests schemas, document ingestion, FAISS/BM25/RRF, CrossEncoder reranker, grounded citation validation, risk scoring, correlation, knowledge graph, all 6 LangGraph agents, claim/recommendation verification, governance policies, approvals, remediation simulation, hash-chained audit trail, JWT/RBAC, SQLite persistence, and SQLi/CORS security.
- **Optional Live Model Tests (`-m integration`)**: Live Ollama (`llama3.2:3b`) and live `all-MiniLM-L6-v2` embedding tests.

## Measured Local Performance (MacBook Pro M1 Pro, 16 GB RAM, 56 KB Chunks)
From `examples/day9_eval_and_benchmark.py`:
- `load_retriever_ms`: `8.14 ms`
- `hybrid_retrieve_ms` (cold model load): `7255.38 ms`
- `cross_encoder_rerank_ms` (cold model load): `5818.22 ms`
- `ollama_grounded_llm_ms` (`llama3.2:3b`): `34377.82 ms`
- `api_health_ms`: `8.79 ms`
- `api_risk_summary_ms`: `5.61 ms`
- `concurrent_10x_health_ms` (5 workers): `7.44 ms`

## ML Evaluation Status
- Member 2's XGBoost and Isolation Forest models are not yet merged into `integration`; therefore no ML precision/recall/F1 scores are claimed here.
