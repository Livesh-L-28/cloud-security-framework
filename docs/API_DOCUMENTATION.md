# API Documentation

All `/api/*` endpoints require `Authorization: Bearer <JWT>` except `POST /api/auth/login`. `GET /health` is public for container probes.

## Authentication & Users
- `POST /api/auth/login` — Issue HS256 JWT (rate-limited: 10 attempts/min/IP).
- `GET /api/auth/me` — Return current authenticated user & role.
- `POST /api/users` — Create user account (**ADMIN** only).

## Findings & Intelligence
- `POST /api/findings` — Ingest normalized AWS/API `FindingInput` (**ADMIN**, **ANALYST**). Returns `201`, `409` on duplicate, `422` on schema error.
- `GET /api/findings` — List findings (all authenticated roles).
- `GET /api/findings/{finding_id}` — Finding details + analysis + governance decision (`404` if missing).
- `POST /api/analyze` — Run 6-agent LangGraph pipeline (**ADMIN**, **ANALYST**).
- `GET /api/incidents` — List correlated incidents.
- `GET /api/risk-summary` — Aggregated risk distribution.

## Governance & Audit
- `GET /api/governance/approvals` — List approval requests.
- `POST /api/governance/approvals/{approval_id}` — Approve or reject a `PENDING` request (**ADMIN**, **APPROVER**). Reviewer identity is taken strictly from the verified JWT; self-approval returns `403`.
- `GET /api/audit` — Retrieve append-only SHA-256 hash-chained audit events.
