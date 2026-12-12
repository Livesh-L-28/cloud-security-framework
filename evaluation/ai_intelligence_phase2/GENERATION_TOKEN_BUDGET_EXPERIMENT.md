# Generation Token-Budget Experiment (Stage 3)

## Setup
- Model: `llama3.2:3b` (`temperature=0`, `seed=746201`, `num_ctx=4096`, `format="json"`)
- 10 representative answerable cases with identical oracle passages and concise evidence-grounded prompt.

## Results
| `num_predict` | Schema Valid | Truncated (`done_reason=length`) | Anchor Found | P50 Latency |
|---:|---:|---:|---:|---:|
| 320 | 10/10 | 0/10 | 6/10 | 2680.5 ms |
| 600 | 10/10 | 0/10 | 6/10 | 1032.7 ms |
| 800 | 10/10 | 0/10 | 6/10 | 995.0 ms |

## Decision
Select `num_predict=600` as the smallest budget that gives a safe margin for multi-finding structured JSON responses without truncation.
