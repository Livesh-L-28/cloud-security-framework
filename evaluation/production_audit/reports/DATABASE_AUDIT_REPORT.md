# Database and audit integrity

**FAIL** for concurrent audit-chain integrity.

| Check | SQLite | PostgreSQL 16.15 |
|---|---|---|
| Alembic | Migrated through 0002 for browser | Migrated through 0002 in disposable container |
| Findings | Actual API and persistence after reconnect | 11/11 stored findings after reconnect |
| Duplicate | HTTP 409 | HTTP 409 |
| Concurrent writes | Full concurrency was not tested | 10/10 HTTP 201, followed by broken hash chain |
| Foreign keys | App engine returned PRAGMA foreign_keys=0 | Orphan analysis rejected, session usable after rollback |
| Audit verification | Original three rows verified. Copied-row change, insertion, internal deletion and reordering detected | 11 rows persisted, chain failed verification |
| Tail removal | Undetected without an externally trusted head checkpoint | No external checkpoint in source |

The SQL audit writer reads the latest head, then appends without serialized head advancement. Two transactions can read the same head. The standalone in-memory AuditTrail does not verify PostgreSQL guarantees. PostgreSQL analysis, incident and approval persistence and container crash recovery were outside this database sample. The audit container was stopped after the test.

The second PostgreSQL run again failed continuity verification. All 11 individual row digests recomputed correctly and two head digests had multiple successors. The first-run summary is preserved in ../security/postgres_first.json.
