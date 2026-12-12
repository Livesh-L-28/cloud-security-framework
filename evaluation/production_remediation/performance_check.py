"""Repeat the mixed read workload against bulk-loaded synthetic rows."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import resource
import secrets
import sys
import tempfile
import time

import numpy as np


def run():
    from fastapi import APIRouter
    from fastapi.testclient import TestClient
    from sqlalchemy import insert, select, text
    from backend.auth import hash_password
    from backend.main import app
    from database.models import FindingORM, UserORM
    from database.session import SessionLocal, engine

    legacy = os.getenv("AEGIS_TEST_LEGACY_READS") == "1"
    if legacy:
        from backend.routes import AnyAuthenticated, DbSession
        from backend.schemas import FindingResponse, RiskSummaryResponse
        from intelligence.threat_intelligence.risk_scoring import RiskLevel

        old = APIRouter()

        @old.get("/api/findings", response_model=list[FindingResponse])
        def unbounded_findings(db: DbSession, _user: AnyAuthenticated):
            return list(db.scalars(select(FindingORM).order_by(FindingORM.id.desc())))

        @old.get("/api/risk-summary", response_model=RiskSummaryResponse)
        def python_risk_summary(db: DbSession, _user: AnyAuthenticated):
            findings = list(db.scalars(select(FindingORM)))
            counts = {level.value: 0 for level in RiskLevel}
            for finding in findings:
                if finding.risk_level in counts:
                    counts[finding.risk_level] += 1
            return dict(total_findings=len(findings),
                        aws_findings=sum(row.source=="AWS" for row in findings),
                        api_findings=sum(row.source=="API" for row in findings),
                        synthetic_findings=sum(row.is_synthetic for row in findings),
                        risk_distribution=counts)

        app.router.routes[:0] = old.routes

    results = {"dialect": engine.dialect.name, "restored_legacy_reads":legacy, "read_mix": "Findings list and risk summary alternating", "stages": []}
    password = secrets.token_urlsafe(18)
    timestamp = datetime(2026, 12, 11, tzinfo=timezone.utc)
    with TestClient(app, raise_server_exceptions=False) as client:
        with SessionLocal.begin() as db:
            db.add(UserORM(username="remediation-load", role="ANALYST", is_active=True,
                           password_hash=hash_password(password)))
        login = client.post("/api/auth/login", json={"username": "remediation-load", "password": password})
        login.raise_for_status()
        headers = {"Authorization": f'Bearer {login.json()["access_token"]}'}
        last = 0
        for size in (100, 1000, 5000, 10000):
            with SessionLocal.begin() as db:
                db.execute(insert(FindingORM), [dict(
                    finding_id=f"synthetic-{i}", source="AWS" if i % 2 else "API",
                    resource_id=f"resource-{i}", resource_type="S3", finding_type="fixture",
                    severity="LOW", description="Synthetic workload.", confidence=.8,
                    timestamp=timestamp, evidence={"fixture_only": True}, is_synthetic=True,
                    risk_level="LOW", risk_score=25,
                ) for i in range(last, size)])
            last = size

            def request(i):
                path = "/api/risk-summary" if i % 2 else "/api/findings"
                start = time.perf_counter()
                response = client.get(path, headers=headers)
                return (time.perf_counter()-start)*1000, response.status_code, len(response.content)

            stage = {"findings": size, "loads": []}
            for concurrency in (1, 5, 10, 25):
                start = time.perf_counter()
                with ThreadPoolExecutor(max_workers=concurrency) as pool:
                    reads = list(pool.map(request, range(max(10, concurrency))))
                duration = time.perf_counter() - start
                stage["loads"].append(dict(
                    parallel=concurrency, requests=len(reads), throughputs=len(reads)/duration,
                    errors=sum(code != 200 for _,code,_ in reads),
                    largest_response_bytes=max(r[2] for r in reads),
                    **{f"p{p}_ms":float(np.percentile([r[0] for r in reads],p)) for p in (50,95,99)},
                ))
            results["stages"].append(stage)
        with SessionLocal() as db:
            explain = "EXPLAIN QUERY PLAN" if engine.dialect.name == "sqlite" else "EXPLAIN"
            queries = ["SELECT * FROM findings ORDER BY id DESC",
                       "SELECT id FROM findings WHERE source = 'AWS' ORDER BY id DESC LIMIT 100",
                       "SELECT risk_level, count(*) FROM findings GROUP BY risk_level"]
            results["plans"] = {query:[list(row) for row in db.execute(text(f"{explain} {query}"))]
                                for query in queries}
    results["peak_rss_macos_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    Path(sys.argv[1]).write_text(json.dumps(results,indent=2)+"\n")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-remediation-load-") as folder:
        os.environ.setdefault("DATABASE_URL", f"sqlite:///{folder}/fresh.db")
        os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(32)
        run()
