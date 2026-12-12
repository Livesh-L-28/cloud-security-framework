# Correlation Failure Analysis

## Root Cause of 50 False Negatives in T4 Experiment A
`evaluate_pair` in `intelligence/threat_intelligence/correlation.py` (lines 89–90) reads `principal` from `finding.evidence["principal"]` (`_get_str(ev1, "principal", "iam_principal", "client_id")`), not from the top-level `FindingInput.principal` attribute.

## Experiment B Results (Contract-Compliant `evidence.principal`)
- `TP=50, FP=0, TN=50, FN=0`
- **Precision**: `1.0000` (100%)
- **Recall**: `1.0000` (100%)
- **F1**: `1.0000` (100%)
