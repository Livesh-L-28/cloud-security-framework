# Llama 3.2 3B vs Gemma 4 12B Comparison (Stage 4)

## Setup
- 15 representative oracle cases (11 answerable + 4 out-of-KB abstention), `num_predict=600`, `temperature=0`, `seed=746201`.

## Results
| Model | Schema Valid | Anchor Found | Citation OK | Abstention | Cold Latency | Warm P50 Latency |
|---|---:|---:|---:|---:|---:|---:|
| `llama3.2:3b` | 15/15 | 7/11 | 7/11 | 4/4 | 971.1 ms | 956.7 ms |
| `gemma4:12b` | 12/15 | 9/11 | 8/11 | 4/4 | 32476.7 ms | 14256.9 ms |

## Decision
Select **`llama3.2:3b`** for the production local inference path: 100% schema validity (15/15), 100% abstention (4/4), and ~15x lower warm latency (0.96s vs 14.26s) with lower host memory pressure.
