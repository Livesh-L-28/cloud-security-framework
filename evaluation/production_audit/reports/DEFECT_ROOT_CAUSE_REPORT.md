# Defect root causes

| Priority | Evidence | Root cause and corrective action |
|---|---|---|
| P0 | S03/S05/S07 and W19/W20 fallback marked verified | Verification ignores operational failure and can pass with insufficient evidence. Propagate explicit unavailable/unverified state into policy and API |
| P0 | PostgreSQL concurrent writes broke chain | Non-serialized head read and append. Make the head update atomic and add external checkpointing |
| P0 | Docker excludes the indexes used by live retrieval | No image provisioning, build or mounted index in Compose. Provision indexes and implement readiness checks |
| P1 | Mixed Metal workflow aborted at native assertion | Cold retrieval in concurrent branches is implicated. Validate startup model initialization with explicit device and compatible pinned dependencies |
| P1 | 9/10 reviewed citations lacked semantic support | Membership and token overlap substitute for entailment. Track findings and supporting claims explicitly |
| P1 | W09 cross-account false incident | Short resource name compared without scope. Normalize identity by source, account and resource namespace |
| P1 | HTTP approval ignores expiry in source | Separate transition bypasses expiry helper. Unify policy and update expected state atomically |
| P1 | OWASP and NIST are landing pages | No ingest coverage gate. Add full primary documents and dated versions |
| P1 | Browser hydration and width issues | Initial session asymmetry is a source hypothesis, and responsive finding layout permits overflow |
| P1 | 15.3-second P95 at 25 readers | Unbounded reads with full finding scans. Add pagination and narrow analysis candidates |
| P2 | Frozen 8→3 differs from actual 10→3 | Runtime parameter set drifts across wrappers. Centralize and test deployed parameters |

Application source remains at the audit baseline. Diagnostics used temporary runtime configuration only.

The audit’s first CPU fallback used an incompatible PyTorch override and caused the subsequent import errors. It was replaced with a scoped, post-import device selector. The corrected run completed successfully at the retrieval layer. Both runs are preserved.
