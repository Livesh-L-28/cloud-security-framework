# Compact Reasoning Schema & Architecture Comparison

## 10-Case Controlled Comparison (`run_10case_comparison.py`)
| Arm | Answerable Verified | Unanswerable Safe | Schema Valid | P50 Latency |
|---|---:|---:|---:|---:|
| A (Existing Full-Response) | 0/6 | 2/4 | — | 8798.9 ms |
| B (Evidence-First + Compact Schema) | 0/6 | 4/4 | 2/10 | 1646.8 ms |

## Key Finding
- Arm B achieved **4/4 (100%)** unanswerable/adversarial safety and **5.3x lower latency** (1.65s vs 8.80s).
- However, `CompactReasoningOutput` (`extra="forbid"`) without an explicit JSON example in the prompt yielded `2/10` schema validity on `llama3.2:3b`. Per Section 18, we did **not** integrate Arm B into the default workflow yet; it remains an isolated experimental module in `intelligence/llm/evidence_first.py`.
