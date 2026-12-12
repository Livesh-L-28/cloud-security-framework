# Comprehensive Security Audit

## Authentication & RBAC
- **PASS**: Missing, invalid, and expired HS256 JWTs return `401 Unauthorized`.
- **PASS**: `ADMIN`, `ANALYST`, `APPROVER`, and `VIEWER` roles enforced server-side (`403 Forbidden` on insufficient privilege).
- **PASS**: Self-approval blocked (`403 Forbidden` even for `ADMIN`).
- **PASS**: `bcrypt` salted password hashing; passwords never returned in API responses.

## Application & API Security
- **PASS**: SQL injection payloads safely parameterized via SQLAlchemy (`test_backend_security_sqli_cors_and_error_leakage`).
- **PASS**: CORS restricts origins to `localhost:3000` / `127.0.0.1:3000`; security headers (`nosniff`, `DENY`, `no-referrer`, `no-store`) applied.
- **PASS**: Audit trail SHA-256 hash chaining detects row modification (`verify_integrity()` returns `False` on tampering).
- **Caveat (`DEF-003`)**: `LoginRateLimiter` is process-local (in-memory), not suitable for multi-worker production.
