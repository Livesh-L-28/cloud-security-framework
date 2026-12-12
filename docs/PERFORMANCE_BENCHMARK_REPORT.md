# Performance Benchmark Report

**Hardware**: MacBook Pro M1 Pro, 16 GB RAM, macOS (`darwin`), 56 KB chunks.

## Measured Latencies
- **FAISS Retrieval (warm, 60-query mean)**: `28.49 ms`
- **BM25 Retrieval (warm, 60-query mean)**: `0.17 ms`
- **Hybrid RRF (warm, 60-query mean)**: `28.73 ms`
- **Hybrid + CrossEncoder Rerank (warm, 60-query mean)**: `185.71 ms`
- **Live Ollama `llama3.2:3b` Grounded Analysis (12-case)**: Mean `19,091.92 ms` (~19.1 s), P95 `30,237.69 ms` (~30.2 s)
- **FastAPI `/health`**: `8.79 ms` | **`/api/risk-summary`**: `5.61 ms` | **10x Concurrent `/health`**: `7.44 ms`
