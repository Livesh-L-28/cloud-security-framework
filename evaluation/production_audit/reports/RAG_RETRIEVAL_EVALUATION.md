# Independent retrieval evaluation

**PARTIALLY VERIFIED.** Frozen binary chunk labels covered 100 queries. There were 79 answerable queries and 21 without answering passages, including 10 deliberately outside the corpus and 11 in nominal API or governance categories with missing guidance. The corpus and labels are S3-heavy. Labels were assigned from the corpus before execution by one reviewer. No second assessor or semantic overlap review with all historical questions was completed.

| Strategy | Recall@3 | Recall@5 | MRR at largest evaluated K | Hit@3 | P50 ms | P95 ms |
|---|---:|---:|---:|---:|---:|---:|
| FAISS | 64.35% | 82.81% | 0.628 at 8 | 58/79 | 17.5 | 45.9 |
| BM25 | 75.32% | 86.81% | 0.741 at 8 | 66/79 | 0.26 | 0.58 |
| Hybrid RRF | 82.17% | 90.40% | 0.784 at 8 | 72/79 | 17.8 | 36.8 |
| Hybrid 8 → rerank 3 | 88.19% | N/A | 0.846 at 3 | 75/79 | 1,088 | 2,294 |
| Hybrid 10 → rerank 3 | 88.19% | N/A | 0.848 at 3 | 75/79 | 1,364 | 2,764 |

The live domain graph requests 10 candidates, reranks to 3 and filters by AWS or OWASP. The requested 8-candidate variant is measured separately. The retriever uses RRF k=60, at least 20 candidates per underlying search and exact chunk-ID fusion. Measurements use unfiltered queries, one reusable loaded engine, and 100 latency samples per strategy including initial load. Runs overlapped the tail of smoke execution. Do not use these as isolated performance targets.

All five strategies returned at least one passage on all 21 out-of-knowledge queries. Empty-result abstention was 0/21. This is a retrieval observation. Generation abstention is a separate gate. The release Recall@5 target is met by ungated Hybrid RRF on this sample. The three-item reranked production output has no Recall@5 result. Full precision, recall, hit rate, MRR, nDCG and individual chunk rankings are in `retrieval_results/`. Metric arithmetic was checked on a known two-result example.

The earlier evaluator uses k values up to 10, returns 10 reranked items and skips no-relevance cases entirely. Its purported reranker warmup passes an empty list, so the model lazy-loads on the first timed rerank. The existing LLM evaluator checks forbidden phrases only in summary and impact, and checks citation-ID membership after a service already enforces it. Its pass flag does not measure required factual coverage or citation entailment. Historical rates are therefore retained as historical results and do not establish these release gates.

A normalized exact comparison found zero query-text matches to the two existing committed retrieval datasets (60 and 30 rows). Conceptual overlap remains likely because the queries target the same small corpus.
