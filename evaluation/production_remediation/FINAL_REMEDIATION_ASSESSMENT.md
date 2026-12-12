# AEGIS remediation assessment

**Release remains blocked.** Fail-open verification and the PostgreSQL chain fork were reproduced before the fixes. Replay, real workflows and isolated persistence checks confirm that those defects now fail closed or serialize correctly. Independent semantic and factual acceptance still lacks production evidence.

| Release gate | Result |
|---|---|
| Fallback incorrectly verified | Zero in three original replays and tested live failures |
| Verification exception incorrectly successful | Zero in the exception regression |
| Unsupported high-impact claim accepted | Zero in the targeted fixture suite. Broad text coverage remains limited |
| Unauthorized governance approval | Blocked in tested HTTP scenarios. Review authorization and repeated attempts retain tests |
| Audit-chain fork | Zero across 42 committed PostgreSQL appends and rollback and worker-exit recovery |
| Retrieval process crash | Zero in the repeated CPU workflow suite. The original automatic Metal crash remains documented |
| False readiness when required artifacts are missing | Zero in isolated missing and corrupt artifact checks |
| Application hydration error | Zero across the Chromium route and viewport run |
| Backend regression failures | Zero across 109 tests, including the live Ollama integration |
| Claim-level factual accuracy ≥90% | Open. Actual smoke required-fact coverage and production acceptance remain below gate |
| Semantic citation correctness ≥90% | Open. The structured classifier and quotation gate lack broad independent semantic evidence |

Processed corpus gaps, connection to AWS scanners and upstream API ML, and end-to-end deployment beyond the isolated environment remain release limitations. Machine metrics and evidence paths are in summary.json. The original audit reports remain in ../production_audit/.

The five-arm study completed 200/200 calls. The reranked arm reached 9/36 raw answer-anchor matches and the final verifier accepted 0/40 outputs. The sampled natural-language replay accepted 0/17 human-supported claims. Under conservative release policy this prevents false confirmation at the expense of withholding useful output. Independent broader claim and citation acceptance remain release blockers.

SQLite read P95 fell from 14.8 seconds to 0.39 seconds at 10,000 findings and 25 readers. The PostgreSQL post-change workload measured 0.47 seconds under the corresponding local conditions. The optional unbounded PostgreSQL comparison was stopped under high host load and yielded no usable before metric.
