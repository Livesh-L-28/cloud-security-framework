# RAG Evaluation Report (60-Query Ablation)

## Corpus Audit
- **Total Documents**: 6 (`aws_chunks.jsonl`: 39, `nist_chunks.jsonl`: 12, `owasp_chunks.jsonl`: 5)
- **Total Chunks**: 56 (FAISS `IndexFlatIP` 384-dim `all-MiniLM-L6-v2` + `BM25Okapi`)
- **Gap (`DEF-002`)**: AWS IAM, EC2/SG, RDS, VPC, and Lambda docs are not yet ingested.

## 60-Query Ablation Results (`evaluation/runners/rag_evaluator.py`)
| Configuration | MRR | Recall@5 | nDCG@5 | Hit@5 | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **A: FAISS Only** | 0.8361 | 0.7833 | 0.6748 | 0.9000 | 28.49 |
| **B: BM25 Only** | 0.8500 | 0.7333 | 0.6562 | 0.9000 | 0.17 |
| **C: Hybrid (FAISS+BM25+RRF)** | **0.8500** | **0.8833** | **0.7442** | 0.9000 | 28.73 |
| **D: Hybrid + CrossEncoder** | 0.8472 | 0.8083 | 0.7076 | 0.9000 | 185.71 |

## Key Finding
Hybrid RRF (`C`) achieved the highest `Recall@5` (`0.8833`, meeting the `>= 0.85` target) and `MRR` (`0.8500`, meeting `>= 0.80`). Cross-encoder reranking (`D`) slightly reduced `Recall@5` on this small 56-chunk corpus while adding `+157 ms` latency.
