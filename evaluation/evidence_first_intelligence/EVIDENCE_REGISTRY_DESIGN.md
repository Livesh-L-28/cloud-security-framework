# Evidence Registry & Deterministic Fact Extraction (`intelligence/llm/evidence_first.py`)

- `EvidenceRegistry.build(finding, retrieved)` separates deterministic observed facts (`RegisteredFact` with `F0`, `F1`, ...) from retrieved KB chunks (`EvidenceCitation` + `chunk_contents`).
- `extract_observed_facts(finding)` deterministically extracts `finding.description` and typed `finding.evidence` key-value pairs without LLM regeneration, eliminating hallucinated `null` fields and missing `observed_facts`.
