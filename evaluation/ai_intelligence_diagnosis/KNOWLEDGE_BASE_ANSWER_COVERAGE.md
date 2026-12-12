# Knowledge-Base Answer Coverage

## Indexed Corpus Inventory
`knowledge_base/processed/` contains **56 total chunks**:
- `aws_chunks.jsonl`: 39 chunks
- `nist_chunks.jsonl`: 12 chunks
- `owasp_chunks.jsonl`: 5 chunks

## Ablation Coverage Matrix (40 Questions)
- **FULLY_SUPPORTED / IN_KB**: 24/40 (Q1, Q3–Q5, Q7–Q26) — relevant chunks exist in `knowledge_base/processed/` and contain the required answer regex.
- **IN_KB_REGEX_MISMATCH**: 4/40 (Q2, Q6, Q27, Q28) — relevant chunks exist in `knowledge_base/processed/`, but the evaluation regex does not match the chunk text verbatim.
- **MISSING_FROM_KNOWLEDGE_BASE**: 8/40 (Q29–Q36) — reference `NIST-RIDGE-V2-1BB973-0001` and `NIST-HARBOR-9B9478-0001`, which are absent from `knowledge_base/processed/`.
- **OUT_OF_KB (Abstention)**: 4/40 (Q37–Q40) — intentionally unanswerable.
