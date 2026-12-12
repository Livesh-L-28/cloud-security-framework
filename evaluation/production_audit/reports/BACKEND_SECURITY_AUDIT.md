# Backend security audit

**PARTIALLY VERIFIED.** Existing regression tests cover JWT expiration, missing credentials, role restrictions, self-approval denial, basic input validation, duplicate handling, CORS and missing-record errors. Actual Chromium and loopback traffic independently exercised login and synthetic data reads. Mocked test paths remain regression evidence only.

| Control | Source and runtime finding |
|---|---|
| Authentication | HS256 and active DB user lookup. An ephemeral fallback secret is process-specific |
| Object scope | Authenticated roles see shared findings, incidents and audit rows. No tenant ACL or ownership boundary is implemented |
| API limits | In-process login limiter. Analysis and finding routes lack matching body-size, rate and pagination controls |
| CORS | Loopback origins are hardcoded |
| Readiness | HTTP health is static and independent of model, database and index availability |
| Data layer | ORM queries parameterize inputs. Independent browser escaping and oversized-body checks were incomplete |
| Deployment | Production hides API docs and sets baseline security headers. Package versions are loosely constrained |

Dependency advisory outputs and coverage limits are in ../security/. No exploit material is included in this defensive report.

The full rerun passed 103/103 regressions with real local Ollama reachable. The earlier offline run passed 102 with one Ollama availability failure. The selected installed Python dependency graph returned 64 advisory entries across four packages in 89 checked. The frontend configured registry reported zero in its lockfile snapshot. Advisory applicability and production-image versions require deployment-specific triage.

The fresh authorization check recorded 15/15 matching HTTP results. Coverage includes missing, expired and untrusted-signature JWTs, valid read access, role and self-review denial, permitted rejection, duplicate review conflict, allowed and disallowed CORS origins, and production API docs configuration. No credentials or tokens are recorded in the result file.
