# Retrieval Failure Diagnosis

## Context Delivery vs. Generation Performance (`ablation.jsonl`)

| Strategy | Schema Valid | Any Relevant Chunk in Context | All Relevant Chunks in Context | Required Anchor Found |
|---|---:|---:|---:|---:|
| `standalone` | 39/40 | 0/36 | 0/36 | 4/36 |
| `no_rag` | 40/40 | 0/36 | 0/36 | 0/36 |
| `faiss` | 30/40 | 32/36 | 31/36 | 9/36 |
| `hybrid_rrf` | 28/40 | 32/36 | 31/36 | 8/36 |
| `reranked_verified` | 31/40 | 33/36 | 30/36 | 9/36 |

## Key Diagnosis
- **Retrieval is NOT the primary bottleneck**: `reranked_verified` delivered at least one relevant chunk in **33/36 (91.7%)** cases and all relevant chunks in **30/36 (83.3%)** cases.
- **Generation & Token Budget ARE major bottlenecks**: Adding retrieved context caused `schema_valid` to drop from `40/40` (`no_rag`) to `28–31/40` (`hybrid_rrf`/`reranked_verified`), largely due to `num_predict=320` truncating JSON responses.
