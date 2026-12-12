# Compact Schema Failure Analysis

## Root Cause of 2/10 Validity in Phase 3
In Phase 3 (`run_10case_comparison.py`), `format="json"` was passed to Ollama without the Pydantic JSON schema or an example, so `llama3.2:3b` added/renamed keys and failed `CompactReasoningOutput` (`extra="forbid"`).

## Fix
Pass `CompactReasoningOutput.model_json_schema()` directly to Ollama's `format` parameter alongside a minimal valid JSON example.
