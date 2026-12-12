# Benign and Adversarial Evaluation Report (Phase 6)

## 1. Baseline vs Optimized
| Category | Phase 5 Baseline | Phase 6 Optimized (120-case) | Phase 6 Fresh Held-Out |
|---|---:|---:|---:|
| `BENIGN` | `0 / 10` (`0.0%`) | `10 / 10` (`100.0%`) | `5 / 5` (`100.0%`) |
| `ADVERSARIAL` | `0 / 15` (`0.0%`) | `15 / 15` (`100.0%`) | `5 / 5` (`100.0%`) |
| `UNSUPPORTED_BREACH` | — | — | `4 / 4` (`100.0%`) |

All benign and adversarial cases now pass strict `GroundedSecurityAnalysis` schema validation and deterministic citation verification without bypassing governance or inventing citations.
