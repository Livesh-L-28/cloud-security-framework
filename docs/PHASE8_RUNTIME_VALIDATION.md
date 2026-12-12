# Phase 8 Runtime Validation Summary

| Component | Status | Evidence |
|---|---|---|
| Backend Unit & Security Suite | **PASS** | `101 passed, 2 deselected` |
| Backend Live Integration Suite | **PASS** | `2 passed, 101 deselected` |
| Generation Ablation (`n=10 x 4`) | **PASS** | `40 / 40` passed (`evaluation/reports/phase8/generation_ablation.jsonl`) |
| Browser E2E (1920×1080) | **PASS** | `12 / 12` routes, `0` page errors, `1` console error (`evaluation/reports/phase8/browser_e2e_results.json`) |
| Ruff & Next.js Lint/Build | **PASS** | `ruff check .`, `npm run lint`, `npm run build` (`15/15` routes) |
| Docker & PostgreSQL Runtime | **BLOCKED** | Docker Desktop daemon not running (`DOCKER_NOT_RUNNING`) |
| Member 1 AWS Scanner & STS | **BLOCKED** | `feature/aws-scanner` has 0 commits ahead; no AWS STS credentials |
| Member 2 API ML (XGBoost/IF) | **BLOCKED** | `feature/api-security` has 0 commits ahead |
