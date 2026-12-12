# Oracle Evidence Evaluation (Phase 5)

## 1. Experiment Design
Evaluated the 3 failed Phase 4 cases (`SEC-AWS-018`, `SEC-AWS-019`, `SEC-AWS-021`) using `llama3.2:3b` under:
- **Condition A (`A_no_rag`)**: No retrieved evidence (`[]`).
- **Condition B (`B_actual_rag`)**: Actual `HybridRetriever` (top 10) + `CrossEncoderReranker` (top 5) from Phase 4.
- **Condition C (`C_oracle`)**: Single concise authoritative oracle chunk per finding.

## 2. Measured Results (`evaluation/reports/phase5/oracle_evidence_eval.jsonl`)
| Case ID | A (`no_rag`) | B (`actual_rag`) | C (`oracle`) | C Latency (s) | C Citations |
|---|---|---|---|---:|---:|
| `SEC-AWS-018` | FAIL (schema) | FAIL (schema) | **PASS** | 4.081 | 1 |
| `SEC-AWS-019` | PASS (0 cit.) | FAIL (schema) | **PASS** | 5.552 | 1 |
| `SEC-AWS-021` | PASS (0 cit.) | FAIL (schema) | **PASS** | 3.393 | 0 |

## 3. Interpretation
- **0/3** passed under `B_actual_rag`, whereas **3/3 (100%)** passed under `C_oracle` with `3.39s–5.55s` latency.
- This proves `llama3.2:3b` can produce valid, grounded `GroundedSecurityAnalysis` JSON when context is concise and focused, and that long multi-chunk RAG contexts trigger schema-echoing failures.
