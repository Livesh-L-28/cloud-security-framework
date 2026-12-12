# Independent Semantic Verifier Benchmark

## Dataset (20 Claim-Evidence Pairs)
- 6 supported claims (5 natural-language paraphrases + 1 structured boolean)
- 4 contradictions (negation, numeric mismatch, opposite boolean)
- 4 unsupported / high-impact breach assertions
- 3 insufficient-evidence claims
- 3 irrelevant-citation pairs

## Results (`use_semantic_nli=True`, `llama3.2:3b`, `temperature=0`, `seed=746201`)
- **True Positives (TP)**: 3/6
- **False Positives (FP)**: 0/14 (0.0% false acceptance)
- **True Negatives (TN)**: 14/14
- **False Negatives (FN)**: 3/6
- **Precision**: **1.000**
- **Recall**: **0.500**
- **F1**: **0.667**

## Conclusion
The hybrid verifier maintains **1.000 precision** (zero false acceptances on contradictions, high-impact breach claims, insufficient evidence, and irrelevant citations) while recovering natural-language paraphrases that the exact-match gate previously rejected (0/17).
