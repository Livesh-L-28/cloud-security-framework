# Latency Outlier Analysis

- **Maximum Latency (`16686.6 ms`)**: Occurred on `T7-AWS-001`, the initial cold-start execution that loaded `all-MiniLM-L6-v2`, `ms-marco-MiniLM-L-6-v2`, and FAISS/BM25 indexes into memory.
- **Warm Execution**: `p50 = 604.4 ms`, `p95 = 1872.7 ms`, `p99 = 2463.1 ms`.
