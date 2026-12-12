# AEGIS production readiness

**FAIL — release blocked.** The platform can process synthetic findings end to end. The audit found unsafe verification outcomes, broken audit-chain integrity under PostgreSQL concurrency, a native mixed-workflow crash, and missing deployment index provisioning. Application source was preserved. This is a local prototype release assessment.

## What the evidence establishes

| Area | Status | Evidence |
|---|---|---|
| LLM reliability | FAIL | Actual Ollama ran. Five of ten smoke answers met the required-fact oracle. Three fallbacks were marked verified |
| Retrieval | PARTIALLY VERIFIED | 100 queries and 500 ranked lists. Hybrid Recall@5 90.40%, reranked 10→3 MRR 0.848. Retrieval emitted results on all 21 unanswerable queries |
| Knowledge base | FAIL | Six reachable primary source URLs and 56 indexed chunks. AWS limited to S3. OWASP and NIST mostly navigation |
| RAG generation | PARTIALLY VERIFIED | 160 live calls. Reranked arm found 10/36 answer anchors versus 0/36 with the same evidence-only prompt and empty evidence. Pure pretrained comparison and full entailment scoring are pending |
| Multi-agent execution | FAIL | All six nodes executed in one mixed workflow. The next mixed case aborted in Metal. The corrected 20-case CPU repeat completed with zero retrieval errors but ten inference-enabled cases still recorded a fallback |
| LangGraph state | PARTIALLY VERIFIED | Actual fan-out, fan-in, verification loop and governance. Correlation output is used for policy and omitted from generation. Concurrent model investigations and durable checkpoints unverified |
| Threat intelligence | PARTIALLY VERIFIED | Weighted risk and benchmark correlations passed their finite scope. An account-scoping case produced a false incident |
| Verification | FAIL | 10/10 review citation IDs valid. 1/10 citations supported a claim. 17/28 manually reviewed claim units supported, with six unsupported, two contradicted and three insufficient |
| Governance | FAIL | No execution allowed in observed tests. Source review found missing HTTP expiry enforcement and review concurrency guards. Outage fallbacks reached governance marked verified |
| Backend security | PARTIALLY VERIFIED | 103/103 regressions after local Ollama was reachable. Actual auth and persistence exercised. No tenant boundary and advisory findings require triage |
| Database | FAIL | Both migration paths exercised locally. PostgreSQL concurrent audit-chain verification failed, and SQLite foreign-key enforcement defaulted off |
| Frontend | FAIL | Eleven authenticated routes, login and logout checked. Five interaction groups passed, while hydration mismatch, mobile overflow, a static agent legend and a separately reconstructed graph remained |
| Failure recovery | FAIL | Model outage, timeout, missing FAISS, corrupt BM25 and unavailable reranker produced a false verified flag. Normal inference recovered after restoration |
| Local performance | FAIL | At 10,000 SQLite findings, 25-reader mixed P95 reached 15.3 s and pair correlation took 83.2 s |
| Deployment | FAIL | The supplied backend image omits the runtime index and does not build it. Compose defines no index volume. A clean image build was not run |
| AWS integration | NOT TESTED | Supported normalized finding ingestion verified with fixtures. Live discovery, scanner rules, SDK behavior and AWS permissions remain unverified |
| API ML integration | NOT TESTED | Normalized API finding ingestion verified with fixtures. Upstream detection and ML accuracy absent from the exercised path |

## Prototype release gates

| Proposed gate | Assessment |
|---|---|
| Structured validity ≥99% | Raw smoke 17/17 parseable into the schema. The application accepted usable model results for only 7/10 cases. Ablation raw schema validity was 159/160 |
| Claim-level accuracy ≥90% | FAIL on hand-reviewed smoke claims, 17/28 supported |
| Citation identifier validity 100% | PASS for 10/10 persisted smoke citations. Raw frozen ablation found one response with unknown IDs among 40 |
| Semantic citation correctness ≥90% | FAIL, 1/10 persisted smoke citations |
| Retrieval Recall@5 ≥85% | PASS for Hybrid RRF, 90.40% macro on 79 answerable queries. Frozen rerank returns just three items |
| Retrieval MRR ≥0.80 | PASS for reranked outputs, 0.848 at 3 on 79 answerable queries |
| Appropriate abstention ≥90% | FAIL for the frozen arm gap proxy, 3/4. Retrieval alone returned results on 21/21 no-answer queries |
| Unsupported claim rate ≤5% | FAIL, 6/28 explicitly unsupported, plus 2/28 contradicted |
| Required agent coverage 100% | All required nodes appeared in 30/30 completed cases using the ten smoke runs and twenty corrected CPU repeats. The automatic-device baseline aborted during W02 |
| Unauthorized approvals or critical policy bypasses zero | NOT TESTED for exhaustive gate coverage. Selected regressions passed and the HTTP review path has unresolved control gaps |
| Unauthorized live remediation zero | PASS for observed local run. No connected AWS executor or AWS access was used |
| Unresolved critical release defects zero | FAIL |
| Backend regression failures zero | PASS, 103/103 on the live rerun |

## Release priorities

1. Propagate model, retrieval and verification failures so a degraded investigation cannot be marked verified or become eligible for an ordinary approval.
2. Serialize PostgreSQL audit-head updates, verify continuity, enforce SQLite foreign keys where supported, and anchor the audit chain externally.
3. Make index and dependency provisioning part of deployment readiness. Validate mixed-domain cold start with a configured device and pinned environment.
4. Add authoritative topic coverage and per-finding evidence boundaries. Revalidate semantic citations, abstention and factual reasoning on a blinded held-out set.
5. Enforce approval expiry and atomic review, scope correlated identities by account, fix browser hydration and pagination, and establish local latency targets before workload retesting.

No application code, deployed resources or repository history were changed. The audit directory contains the raw results and reasons for incomplete checks. The 200-case deterministic grid is separate from LLM quality scoring. Browser results apply to the existing compiled production build. Latency reflects the measured laptop and the recorded background activity.
