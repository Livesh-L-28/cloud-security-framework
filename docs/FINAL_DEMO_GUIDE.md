# Final Demo Guide (Phase 7)

## DEMO MODE (Operational)
1. Ensure Ollama is running (`ollama serve`) with `llama3.2:3b`.
2. Start FastAPI backend: `PYTHONPATH=. uvicorn backend.main:app --reload --port 8000`
3. Start Next.js frontend: `cd frontend && npm run dev`
4. Submit synthetic AWS/API findings via the dashboard or API; all RAG, `llama3.2:3b` investigation, claim verification, governance, and audit logging execute live.

## LIVE MODE (Blocked)
- Requires authorized read-only AWS STS credentials (`AWS_PROFILE` / IAM role) and Member 1/2 branch merges.
