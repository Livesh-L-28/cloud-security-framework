# Evaluation integrity

The original audit evidence and frozen labels are retained. The new regression cases distinguish output parsing, lifecycle, semantic gating, authorization, database chain integrity, readiness and deployment, browser behavior and read performance. Previously, fixture prose could satisfy word overlap, a fallback test explicitly expected successful verification, and application suites missed PostgreSQL write serialization. Positive workflow fixtures now carry explicit supported observations. Negative tests enforce empty-claim, unsupported-claim, verification-exception and stale approval behavior.

The generation experiment defines five separate arms on the same frozen 40 questions. They use standalone general analysis, evidence-only without evidence, FAISS, hybrid RRF and reranked hybrid with the revised verifier. The arms share a model, schema, seed, context and generation parameters. Raw answers, required anchor matches, source ID support, abstention proxy and post-verification acceptance are recorded separately. Anchor matching cannot substitute for human claim or citation-entailment review.

The original 200-case results remain split into 180 deterministic outcomes and 20 ingestion-only outcomes. No aggregate AI accuracy is inferred from them.

The final regression run passed 109 tests, including the existing live Ollama integration. One early test invocation initialized the default SQLite schema and created an empty audit-head table. The table was removed after backing up the database, and later test runs used disposable SQLite paths.

A manually reviewed purposive sample covers five question IDs across all five arms. It exposes a limitation in the frozen regex score. The IgnorePublicAcls anchor matched responses that merely repeated the question or claimed that the evidence did not answer it. Two arms correctly named the requested bucket-policy call, including one answer the final gate withheld. The review labels and rationale are in ablation_manual_sample.tsv. The sample does not establish a population-level factual or citation-accuracy estimate.

## Completed five-arm study

All 200 requests completed. The effective model was Llama 3.2 3B on Ollama 0.40.22, with the cached digest recorded in model_identity.json. The 40 questions and five arms used temperature zero, seed 746201, context 4096 and output limit 320. Structured output failures remain in the denominator; several retrieval-arm failures ended in incomplete JSON. The client did not retain the server's per-call termination reason.

| Arm | Valid JSON | Answer anchors | Cited expected source | Manual abstention | Total P50 |
|---|---:|---:|---:|---:|---:|
| Standalone general security analysis | 39/40 | 4/36 | 0/36 | 4/4 | 3.86 s |
| Evidence-only, empty evidence | 40/40 | 0/36 | 0/36 | 4/4 | 2.43 s |
| FAISS | 30/40 | 9/36 | 12/36 | 3/4 | 6.59 s |
| Hybrid RRF | 28/40 | 8/36 | 8/36 | 4/4 | 6.53 s |
| Reranked hybrid with final verification | 31/40 | 9/36 | 9/36 | 4/4 | 7.66 s |

The final gate accepted 0/40 reranked outputs. No incorrect output was accepted, and accepted precision is undefined without any acceptances. The conservative final classifier outcomes for each arm are stored separately from raw outputs in ablation_post_verification.jsonl. Manual abstention excludes one schema failure. Source-ID counts measure expected passage coverage. Manual entailment judgments concern the reviewed sample only. These results support retention of the release block.
