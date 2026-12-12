# Security Architecture & Hardening

## Controls Implemented
1. **JWT Authentication (`HS256`)**: Token signature and `exp` expiry validated on every `/api/*` request (`401 Unauthorized` on missing/invalid/expired tokens).
2. **Password Hashing**: `bcrypt` per-user salted hashing (`hash_password` / `verify_password`).
3. **RBAC**: `ADMIN`, `ANALYST`, `APPROVER`, and `VIEWER` enforced server-side via `require_roles(...)` (`403 Forbidden` on insufficient privilege).
4. **No Self-Approval**: `process_approval_action()` blocks users from approving/rejecting requests they initiated (`403`).
5. **Rate Limiting**: Sliding-window rate limiter on `POST /api/auth/login` (`429 Too Many Requests`).
6. **HTTP Hardening**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on `/api/*`, and Swagger/OpenAPI disabled when `ENV=production`.
7. **Tamper-Evident Audit Trail**: SHA-256 hash chaining (`previous_hash`, `event_hash`). *Note: Hash chaining detects post-hoc database modification but does not independently prevent privileged OS/DB-admin tampering.*
8. **No Live AWS Execution**: `execution_allowed` is always `False`; remediation is simulation-only.
