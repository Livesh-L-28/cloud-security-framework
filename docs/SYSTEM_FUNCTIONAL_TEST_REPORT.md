# System Functional Test Report

## Deterministic & Automated Suites
- **Pytest Non-Integration Suite**: **97 passed**, 2 deselected, 0 failed.
- **Risk Scoring (25 cases)**: **25 / 25 PASS** (`100%`).
- **Threat Correlation (20 cases)**: **TP=10, TN=10, FP=0, FN=0** (`Precision=1.0, Recall=1.0, F1=1.0`).
- **Claim Verification (20 cases)**: **20 / 20 PASS** (`100%` across `SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`).
- **Governance & Audit**: Deterministic policy enforcement, approval lifecycle, and SHA-256 tamper detection **PASS**.
- **Member 2 ML (XGBoost / Isolation Forest)**: **BLOCKED / NOT TESTED** (not yet merged into `integration`).
- **Interactive Browser E2E**: **BLOCKED / NOT TESTED** (`chrome_devtools` / Playwright unavailable).
