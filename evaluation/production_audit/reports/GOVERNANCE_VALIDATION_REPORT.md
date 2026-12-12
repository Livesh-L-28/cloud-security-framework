# Governance validation

**FAIL** for production enforcement. The independent function benchmark exercised ALLOW, WARN, REQUIRE_INVESTIGATION, REQUIRE_HUMAN_APPROVAL and BLOCK across 20 variants. All returned execution_allowed=false.

The graph persists a reduced decision enum. BLOCK and REQUIRE_HUMAN_APPROVAL share an action, and ALLOW and WARN both become advisory. The HTTP review transition does not enforce expires_at and has no serialized or conditional PENDING update. These are source findings. Existing tests cover representative role and self-approval denials. Live exhaustive concurrent and replay approval checks were not completed.

The degraded analysis paths still reached governance with a positive verification flag. Investigation failures and policy readiness must be made explicit before approval. The remediator is a dry-run simulator and the audited application has no connected AWS executor.

An independent local HTTP check observed 403 for a viewer review and for an administrator reviewing their own request. A separate approver successfully rejected a valid pending record, and a repeated review returned 409. The Chromium interaction used fixture state and also displayed the resulting audit entry. Approval expiry and overlapping reviewers remain release gaps.
