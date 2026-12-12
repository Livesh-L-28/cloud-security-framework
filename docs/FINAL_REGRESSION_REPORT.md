# Final Regression Report (Phase 5)

- `ruff check .`: **All checks passed!**
- `PYTHONPATH=. pytest -m "not integration" -q`: **101 passed, 2 deselected, 2 warnings**
- `cd frontend && npm run build`: **Compiled successfully** (`15/15` static pages generated)
- **Blocked / Not Tested**: Interactive browser E2E (`chrome_devtools` / Playwright unavailable) and Docker/PostgreSQL runtime (Docker Desktop daemon unavailable).
