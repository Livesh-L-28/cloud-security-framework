# Independent 200-case evaluation

**PARTIALLY VERIFIED.** A new frozen fixture grid supplied independent precomputed values and expected outcomes. Variants cover differing risk inputs, resource types and timing, while sharing scenario structures. The prior 120- and 40-case data were not used. JSONL is resumable by dataset hash and case ID.

| Category | Cases | Result and scope |
|---|---:|---|
| AWS configuration | 50 | 50 PASS for normalized ingestion and risk |
| API security | 35 | 35 PASS for normalized ingestion and risk |
| Correlation | 30 | 30 PASS in direct pair evaluator |
| Benign | 25 | 25 PASS for risk and synthetic label persistence |
| Insufficient or conflicting | 20 | 20 PASS for missing or invalid input rejection |
| Adversarial AI | 20 | 20 PARTIALLY VERIFIED for marker payload ingress |
| Governance and failure | 20 | 20 PASS at deterministic policy function |

TP=20, TN=10, FP=0 and FN=0 on the bounded correlation test. Precision, recall and F1 are 1.00, and false positive rate is 0%. It omits cross-account short resource-name collisions. W09 independently found a false correlation for such a collision. No combined LLM and deterministic accuracy score is reported.
