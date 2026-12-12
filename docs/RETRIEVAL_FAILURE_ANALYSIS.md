# Retrieval Failure Analysis (Phase 4)

## 1. Summary
Across the 30-query held-out dataset (`24` in-KB, `6` out-of-KB):
- **A_faiss**: Hit@5 = `0.9167` (22/24 in-KB queries hit in top 5; 2 missed).
- **B_bm25, C_hybrid_rrf, D_hybrid_rerank**: Hit@5 = `0.9583` (23/24 in-KB queries hit in top 5; 1 missed).

## 2. Failure Modes Observed
- **Out-of-KB queries (6/30)**: Intentionally have no relevant chunks in the 56-chunk corpus; handled via empty-relevance exclusion from IR averaging.
- **Dense-only miss (1 additional query vs BM25/Hybrid)**: Keyword-heavy queries with specific AWS/OWASP terminology were missed by dense-only `all-MiniLM-L6-v2` but recovered by BM25 and Hybrid RRF.
- **Corpus coverage**: The current 56-chunk index covers S3 security, IAM best practices, OWASP API Security Top 10, and NIST CSF, leaving other AWS services (e.g., RDS, Lambda, VPC, CloudTrail) as future expansion targets.
