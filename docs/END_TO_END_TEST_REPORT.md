# End-to-End Test Report (Phase 7)

- **Backend Non-Integration Suite**: `101 passed, 2 deselected` (`PYTHONPATH=. pytest -m "not integration" -q`).
- **Backend Integration Suite**: `2 passed, 101 deselected` (`PYTHONPATH=. pytest -m integration -v`, real SentenceTransformer + live Ollama).
- **Frontend**: `npm run lint` (`0 errors, 1 warning`) and `npm run build` (`15/15` routes compiled).
- **Interactive Browser E2E**: **BLOCKED** (`chrome_devtools` and `playwright` unavailable).
