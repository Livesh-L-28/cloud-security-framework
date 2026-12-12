# RAG generation ablation

**PARTIALLY VERIFIED.** Completed 160 real calls across 40 fresh questions and four arms. All arms used the same cached Llama 3.2 3B artifact, schema, evidence-only system instruction and character truncation. The no-retrieval arm received an empty evidence list. This measures the effect of supplying retrieval under the frozen instruction, which tells the model to answer from evidence. It cannot establish an advantage over an unrestricted standalone Llama prompt.

The three retrieval arms used a rebuilt isolated copy of the production corpus plus three fictional policy files. This included current and superseded policy versions and a cross-document requirement. FAISS and RRF selected up to three evidence chunks. The frozen retrieval arm reranked the 10 candidates used by the actual agents to three. The study called the actual Ollama client and prompt builder with one request per arm and case, without production service retries or metadata rewriting. The baseline corpus and application remained untouched.

| Arm | Schema | Expected answer anchor | Cited an expected passage | Gap proxy on 4 unanswerable | P50 request + retrieval |
|---|---:|---:|---:|---:|---:|
| No retrieval | 40/40 | 0/36 | 0/36 | 4/4 | 1.79 s |
| FAISS | 39/40 | 9/36 | 20/36 | 3/4 | 7.16 s |
| Hybrid RRF | 40/40 | 9/36 | 16/36 | 2/4 | 6.56 s |
| Hybrid with reranking | 40/40 | 10/36 | 20/36 | 3/4 | 7.59 s |

The anchor is a pre-frozen condition on summary and observed facts. It can match a phrase in an internally contradictory response. Citation coverage counts a supplied expected ID in any citation, independent of entailment. The gap proxy requires a limitations field and no citation. Seventy-five percent on four cases is not sufficient evidence for the 90% gate.

In the eight fictional-policy questions, the reranked arm matched two anchors. One (31) said 47 days but also denied that this was a retention interval, and it omitted a citation. The other (36) provided the expected custodian, deadline and both source IDs. FAISS answered the 11-hour exception (35) but did not cite the policy. Both FAISS and hybrid sometimes cited a passage containing the answer while claiming the fact was unavailable. These outcomes confirm that passage selection, extraction, and citation entailment differ.

The benchmark detects a benefit over the constrained empty-evidence arm, but the one-anchor difference between the reranked and other retrieval arms is insufficient to establish a meaningful improvement. Full human assertion labeling, recommendation safety and repeated-run consistency were not completed for all 160 outputs. The complete prompts, real responses, expected citations and timing are in ../raw_responses/ablation.jsonl.
