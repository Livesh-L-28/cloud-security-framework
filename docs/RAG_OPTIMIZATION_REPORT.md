# RAG Optimization Report (Phase 2)

## Cross-Encoder Error Analysis
Per-query analysis of `evaluation/reports/retrieval_results.jsonl` (60 queries) showed **6 demotions** (`RET-002`, `RET-012`, `RET-022`, `RET-032`, `RET-042`, `RET-052`), all for keyword query `"Block Public Access settings for Amazon S3"`, where `Hybrid RRF` ranked `AWS-S3-BLOCK-PUB-E1085B-0002` at `#1` (`MRR=1.0`) while `ms-marco-MiniLM-L-6-v2` promoted `AWS-S3-BLOCK-PUB-E1085B-0016` above it (`MRR` dropped to `0.3333`–`0.5`) and added `+157 ms` latency.

## Configurable Retrieval Strategies
Updated [retriever.py](file:///Users/livesh/cloud_security/intelligence/rag/retriever.py) to support `strategy` (`"faiss"`, `"bm25"`, `"hybrid_rrf"`), with **`"hybrid_rrf"`** as the recommended default (`Recall@5=0.8833`, `MRR=0.8500`, `nDCG@5=0.7442`, `28.73 ms` mean latency).
