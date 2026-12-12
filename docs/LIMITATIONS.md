# Known Limitations

1. **Pending Member 1 & Member 2 Integration**: AWS collectors (Member 1) and API ML detectors (Member 2) live on separate feature branches and have not yet been merged into `integration`.
2. **No Live AWS Remediation**: Remediation is simulation-only (`execution_allowed=False`).
3. **PostgreSQL & Interactive Browser**: Tested with SQLite + Alembic locally; PostgreSQL server and interactive Chrome DevTools automation were unavailable in the local test environment.
4. **Local LLM Latency**: `llama3.2:3b` inference on M1 Pro takes ~34s per grounded call, unsuitable for high-throughput synchronous traffic without async queuing.
5. **Audit Trail Scope**: SHA-256 hash chaining detects post-hoc row modification but does not prevent tampering by a privileged OS/DB administrator.
6. **Academic Prototype**: Not certified for production compliance (SOC 2, ISO 27001, PCI DSS).
