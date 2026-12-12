# Academic Demonstration Guide

1. **Start Ollama**: `ollama serve` (ensure `llama3.2:3b` is pulled).
2. **Migrate & Seed Users**:
   ```bash
   PYTHONPATH=. alembic upgrade head
   ```
   Create an `ANALYST` and `APPROVER` user (or run `examples/day6_langgraph_workflow.py` and `examples/day7_governance_and_verification.py` for CLI demos).
3. **Start Backend & Frontend**:
   ```bash
   PYTHONPATH=. uvicorn backend.main:app --reload --port 8000
   cd frontend && npm run dev
   ```
4. **Walkthrough in Dashboard (`http://localhost:3000`)**:
   - Sign in as `ANALYST` → click **Run Synthetic Demo** (clearly labeled `SYNTHETIC`).
   - Filter by **AWS** / **API**, inspect AI investigation citations and verification status.
   - View **Correlated Incidents** (`INC-*`) and **Audit Trail**.
   - Sign out and sign in as `APPROVER` → Approve or Reject the pending remediation request (note: self-approval is blocked with `403`).
