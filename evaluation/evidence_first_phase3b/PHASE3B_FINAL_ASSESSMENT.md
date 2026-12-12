# Phase 3B Final Assessment

## Resolved
1. **Compact Schema Validity**: Passing `CompactReasoningOutput.model_json_schema()` to Ollama's `format` parameter + explicit JSON example raised `llama3.2:3b` schema validity from **2/10 → 10/10 (100%)**.
2. **MPS / OpenMP Segmentation Fault**: Isolated to `tests/test_embeddings.py::test_real_sentence_transformer_embedding` (exit code 139). Resolved by setting `OMP_NUM_THREADS=1` alongside `AEGIS_RETRIEVAL_DEVICE=cpu`.

## Remaining Gate Blocker (Per Section 8: Stop & Report)
- In the 10-case controlled retest, `llama3.2:3b` achieved `10/10` schema validity and `4/4` unanswerable safety, but `0/6` answerable verified (`gemma4:12b`: `2/10` schema valid, `0/6` answerable verified, `17.1s` P50).
- Therefore, per Section 8 & 9, `evidence_first.py` was **not** integrated into the default Investigation Agent workflow yet.
