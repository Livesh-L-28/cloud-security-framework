# Local Runtime Validation Report — AEGIS (Cloud Security Intelligence)

## 1. Runtime Environment
- **OS / Hardware**: macOS (Apple Silicon M1 Pro, 16 GB RAM)
- **Database**: SQLite (`sqlite:///./cloud_security.db`, Alembic `0002_add_users_table`)
- **Local LLM**: Ollama `0.40.21` with `llama3.2:3b`
- **Backend**: FastAPI + Uvicorn (`http://127.0.0.1:8000`)
- **Frontend**: Next.js 16.5.1 Turbopack (`http://localhost:3000`)

---

## 2. Exact Startup Commands & Application URLs
- **Frontend URL**: `http://localhost:3000`
- **Backend API URL**: `http://127.0.0.1:8000` (Swagger docs: `http://127.0.0.1:8000/docs`)
- **Local Test Accounts** (seeded in local SQLite):
  - `local_admin` (`ADMIN`)
  - `local_analyst` (`ANALYST`)
  - `local_approver` (`APPROVER`)
  - `local_viewer` (`VIEWER`)
  *(Password set during local initialization: `AegisLocal#2026`)*

---

## 3. Live API & E2E AI Pipeline Results
| Check | Status | Actual Result |
| :--- | :--- | :--- |
| `GET /health` | **PASS** | `200 OK` |
| `GET /api/findings` (no token) | **PASS** | `401 Unauthorized` |
| `POST /api/auth/login` (bad password) | **PASS** | `401 Unauthorized` |
| `POST /api/findings` (`VIEWER` role) | **PASS** | `403 Forbidden` |
| `POST /api/findings` (AWS S3 + API Auth, `ANALYST`) | **PASS** | `201 Created` (`LIVE-AWS-2430`, `LIVE-API-2430`) |
| `POST /api/analyze` (Live LangGraph + RAG + Rerank + Ollama) | **PASS** | `200 OK` (`84,201.22 ms`, `correlated_incidents=1`, `verification_passed=true`) |
| `POST /api/governance/approvals/{id}` (self-approval by `ANALYST`) | **PASS** | `403 Forbidden` |
| `POST /api/governance/approvals/{id}` (by `APPROVER`) | **PASS** | `200 OK` (`APPROVED`) |
| `GET /api/audit` | **PASS** | `200 OK` (`5` hash-chained events) |

**Observed Behavior Note**: During `POST /api/analyze`, `llama3.2:3b` omitted `approval_required` in its JSON output, triggering `investigation_agent`'s safe fallback (`node_errors` recorded, `approval_required=True` preserved, no fabricated citations).

---

## 4. Browser Testing Results
- **Automated Browser E2E**: **NOT TESTED / BLOCKED** (`chrome_devtools` MCP server unavailable in this environment).
- **Manual Browser Checklist** (ready to run at `http://localhost:3000`):
  1. Sign in as `local_analyst` at `/login`.
  2. Verify Overview metrics & charts at `/`.
  3. Inspect `LIVE-AWS-2430` and `LIVE-API-2430` in `/findings` and open the detail drawer.
  4. Check `/incidents` for the correlated incident, `/knowledge-graph` for React Flow nodes, and `/audit` for the 5 hash-chained events.
  5. Sign out, sign in as `local_approver`, and verify `/governance` approval controls.

---

## 5. Final Readiness Assessment
- **Local Academic Demonstration**: **READY** — Both FastAPI (`127.0.0.1:8000`) and Next.js (`localhost:3000`) are running live with SQLite, Ollama (`llama3.2:3b`), and all 4 RBAC test accounts.
- **Production Readiness**: **NOT RECOMMENDED** (pending Member 1 & Member 2 branch merges, Docker/PostgreSQL runtime verification, and shared Redis rate limiting).
