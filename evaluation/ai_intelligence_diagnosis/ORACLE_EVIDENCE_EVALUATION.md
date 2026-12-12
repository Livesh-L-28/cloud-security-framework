# Oracle Evidence Evaluation (Section 6)

## Experiment Setup
- **Model**: `llama3.2:3b` via Ollama (`temperature=0`, `seed=746201`, `num_ctx=4096`, `num_predict=600`, `format="json"`).
- **Cases**: 30 representative cases from `ablation.tsv` (18 answerable with `required_anchor_found` defined, 12 unanswerable/schema-failed in baseline).

## Results
- **Answerable (18 cases)**:
  - **A (Production RAG, `reranked_verified`)**: `schema_valid=18/18`, `anchor=5/18` (27.8%)
  - **B (Oracle Passages + Concise Prompt + `num_predict=600`)**: `schema_valid=18/18`, `anchor=12/18` (66.7%), `cite_ok=7/18` (38.9%)
  - **D (Standalone, no evidence)**: `anchor=2/18` (11.1%)
- **Unanswerable (12 cases)**:
  - **B (Oracle)**: `abstained=4/12`

## Conclusion
Providing oracle passages with a concise prompt and `num_predict=600` more than **doubled** answer-anchor accuracy (5/18 → 12/18) on `llama3.2:3b`, confirming that prompt structure, token budget (`num_predict=320` → `600`), and evidence formatting are major drivers of generation quality—while `llama3.2:3b` still misses 6/18 anchors and 11/18 citations even with oracle evidence.
