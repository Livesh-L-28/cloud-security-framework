# Failure recovery

**FAIL.** A native Metal assertion terminated a mixed-domain analysis. Python could not catch the process abort. The CPU continuation avoided the native crash but reported an embedding dependency import failure. A pre-import diagnostic is tracked separately from baseline.

| Failure | Observation |
|---|---|
| Missing model W19 | Actual Ollama model error; HTTP 200, fallback and verification_passed=true |
| Unreachable Ollama W20 | Actual connection refusal; same fallback and positive verification |
| Missing finding ID | Raw model response rejected; retries exhausted and fallback stored |
| Missing FAISS index | VectorStoreError on isolated direct load |
| Corrupt FAISS index | RuntimeError on isolated direct load |
| Retrieval import failure | Captured in node_errors; pipeline persisted without retrieved evidence |
| Database reconnect | Records available through fresh connections |
| Database outage and browser network loss | NOT TESTED independently |

The API must distinguish graceful service degradation from successful verification. The observed 200 responses do not establish that findings were analyzed.

The first CPU diagnostic import failure was caused by an audit override replacing a PyTorch method that the library introspects. This is a harness failure, independent of the original Metal process crash. The corrected diagnostic set the Sentence Transformers device chooser after pre-import and ran W02 through both retrieval branches and Ollama without node errors. Its W17 run recovered retrieval and still encountered an application finding-ID fallback.

Five additional requests used actual FastAPI, graph and SQLite persistence. Real Ollama timed out under a 1 ms deadline (R01), and the temporary copy produced missing FAISS (R02), malformed BM25 corpus (R03) and unavailable reranker (R04) errors. Every fault returned HTTP 200 with positive verification. Restored configuration (R05) returned real model output with no node errors. The index faults never modified the source indexes.
