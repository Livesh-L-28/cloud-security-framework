# Evaluation Label Integrity Report

## Summary of Findings

1. **Ablation Dataset (`evaluation/production_audit/datasets/ablation.tsv`, 40 questions)**:
   - **28 questions (Q1–Q28)** map to real chunks in `knowledge_base/processed/*.jsonl`.
   - **8 questions (Q29–Q36, `fiction`/`multi`)** reference synthetic chunks (`NIST-RIDGE-V2-1BB973-0001`, `NIST-HARBOR-9B9478-0001`) that are **not present** in `knowledge_base/processed/*.jsonl`.
   - **4 questions (Q37–Q40, `out`)** are out-of-KB abstention cases with no relevant chunks.
   - **4 regexes (Q2, Q6, Q27, Q28)** in `ablation.tsv` fail to match even the ground-truth relevant chunks due to rigid ordering/regex patterns (e.g., `Q27` requires `resource.based.*most restrictive` on a single line without `re.DOTALL`).
   - **Overly restrictive / brittle regexes**: As documented in `ablation_manual_sample.tsv`, regexes like `IgnorePublicAcls` matched responses that merely repeated the question or stated evidence was unavailable.

2. **Smoke Dataset (`smoke_required_facts_after.tsv`, 10 cases)**:
   - 5/10 passed raw required-fact review (`S02`, `S04`, `S05`, `S07`, `S09`).
   - 5/10 failed (`S01`, `S03`, `S06`, `S08`, `S10`) due to genuine generation/reasoning gaps (misattribution, failing to state that missing telemetry cannot establish status, over-generalizing from limited samples).
