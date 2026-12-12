# AEGIS remediation evidence

Start with the [defect register](CRITICAL_DEFECT_REGISTER.md), [readiness assessment](FINAL_REMEDIATION_ASSESSMENT.md) and [machine-readable results](summary.json). The original [production audit](../production_audit/README.md) remains available as the baseline.

- Replay exact recorded negative cases with replay_smoke.py.
- Recompute deterministic claim results with evaluate_claims.py and the frozen claim_evidence.jsonl checksum.
- Inspect the baseline and fixed PostgreSQL evidence in postgres_before.json and postgres_after.json.
- Review the live API and Ollama results under raw_responses/ and timing evidence under agent_traces/.
- Find real Chromium output in security/ and screenshots/.
- Regenerate summary.json with summarize.py.

Run Python evidence programs from the repository root with PYTHONPATH=. The live experiments require a separately started local Ollama. Database and readiness programs provision disposable state. The retrieval probes use cached models. Migration 0003 makes legacy investigation status conservative without modifying existing audit rows. Applying migrations to an installed environment is a deployment operation.
