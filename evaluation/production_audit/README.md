# AEGIS production audit

Start with [the readiness assessment](reports/FINAL_PRODUCTION_READINESS_ASSESSMENT.md) and [machine-readable summary](summary.json). The system inventory is in [reports](reports/PRODUCTION_SYSTEM_INVENTORY.md), along with the other requested reports.

| Evidence | Location |
|---|---|
| Frozen fixtures, checksums and human smoke reviews | datasets/ |
| Reproducible local runners | runners/ |
| Actual Ollama prompts, responses and persisted outcomes | raw_responses/ |
| Per-query retrieval, index provenance and rebuild checks | retrieval_results/ |
| Timed agent node execution and joined audit trail | agent_traces/ |
| SQLite workload measurements | performance/ |
| Browser, regression, persistence, dependencies and failure logs | security/ |
| Actual Chromium screenshots | screenshots/ |

Run from the repository root with the installed app dependencies and `PYTHONPATH=.`. Verify frozen fixture hashes with `shasum -a 256 -c evaluation/production_audit/datasets/frozen.sha256`. Corpus and index rebuilding use only caches when `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1` are set. The live and ablation runners use the Ollama endpoint specified by the audit environment, with model `llama3.2:3b`. The browser and PostgreSQL runners use temporary, isolated state. The browser requires the frontend production build and cached Playwright Chromium. PostgreSQL requires a cached `postgres:16-alpine` image and Docker daemon access.

`runners/consolidate.py` regenerates the final machine-readable inventory, trace index and metrics. Do not remove baseline evidence when rerunning diagnostics. Live, retrieval, ablation and benchmark runners resume against their frozen dataset hashes. Timing comparisons should account for runtime environment and warmup. Cases, rankings and model responses are synthetic local audit evidence and confer no assertion of real cloud discovery.
