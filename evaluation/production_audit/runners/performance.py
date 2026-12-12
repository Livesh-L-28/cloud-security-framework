"""Controlled SQLite and FastAPI read workload, without per-finding inference."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import resource
import secrets
import statistics
import subprocess
import tempfile
import time

import numpy as np

AUDIT = Path(__file__).resolve().parents[1]
SEED = 746201


def timings(samples):
    return {
        "requests": len(samples), "errors": sum(status != 200 for _, status in samples),
        "mean_ms": statistics.mean(elapsed for elapsed, _ in samples),
        **{f"p{p}_ms": float(np.percentile([v for v, _ in samples], p)) for p in (50, 95, 99)},
    }


def run(directory, report):
    os.environ.update(DATABASE_URL=f"sqlite:///{directory}/load.db",
                      JWT_SECRET_KEY=secrets.token_urlsafe(48))
    from fastapi.testclient import TestClient
    from sqlalchemy import func, select
    from backend.auth import hash_password
    from backend.main import app
    from backend.service import _orm_to_finding_input
    from database.models import FindingORM, UserORM
    from database.session import SessionLocal
    from intelligence.threat_intelligence.correlation import correlate_findings
    from intelligence.threat_intelligence.knowledge_graph import SecurityKnowledgeGraph

    rng = random.Random(SEED)
    password = secrets.token_urlsafe(24)
    with TestClient(app, raise_server_exceptions=False) as client:
        with SessionLocal() as db:
            db.add(UserORM(username="load-analyst", role="ANALYST", is_active=True,
                           password_hash=hash_password(password)))
            db.commit()
        token = client.post("/api/auth/login", json={"username":"load-analyst","password":password})
        token.raise_for_status()
        headers = {"Authorization": f'Bearer {token.json()["access_token"]}'}
        last = 0
        for size in (100, 1000, 5000, 10000):
            start = time.perf_counter()
            ingestion = []
            for i in range(last, size):
                payload = {
                    "finding_id": f"LOAD-SYNTHETIC-{i:05}", "source": "AWS" if i % 2 == 0 else "API",
                    "resource_id": f"synthetic-resource-{i:05}", "resource_type": "synthetic",
                    "finding_type": "workload_fixture", "severity": rng.choice(["LOW","MEDIUM","HIGH","CRITICAL"]),
                    "description": "Deterministic synthetic workload record.", "confidence": rng.random(),
                    "timestamp": "2026-12-09T12:00:00Z", "is_synthetic": True,
                }
                req = time.perf_counter()
                response = client.post("/api/findings", json=payload, headers=headers)
                ingestion.append(((time.perf_counter() - req) * 1000, response.status_code))
            duration = time.perf_counter() - start
            stage = {"size": size, "new_records": size - last,
                     "ingest_per_second": (size-last) / duration,
                     "ingest": timings([(ms, 200 if status == 201 else status)
                                        for ms, status in ingestion]), "reads": []}
            with SessionLocal() as db:
                query = time.perf_counter()
                filtered = db.scalar(select(func.count()).select_from(FindingORM).where(FindingORM.source == "AWS"))
                stage["db_filter_ms"] = (time.perf_counter() - query) * 1000
                stage["filtered_aws"] = filtered
                findings = [_orm_to_finding_input(r) for r in db.scalars(select(FindingORM)).all()]
            assert len(findings) == size
            start_graph = time.perf_counter()
            graph = SecurityKnowledgeGraph()
            for finding in findings:
                graph.add_finding(finding)
            stage["graph_ms"] = (time.perf_counter() - start_graph) * 1000
            stage["graph"] = graph.summary()
            start_corr = time.perf_counter()
            incidents = correlate_findings(findings)
            stage["correlation_ms"] = (time.perf_counter() - start_corr) * 1000
            stage["incidents"] = len(incidents)

            def request(i):
                path = "/api/risk-summary" if i % 2 else "/api/findings"
                begin = time.perf_counter()
                response = client.get(path, headers=headers)
                return (time.perf_counter() - begin) * 1000, response.status_code

            for concurrency in (1, 5, 10, 25):
                start_read = time.perf_counter()
                with ThreadPoolExecutor(max_workers=concurrency) as pool:
                    reads = list(pool.map(request, range(max(10, concurrency))))
                stage["reads"].append({
                    "concurrency": concurrency, **timings(reads),
                    "throughput_per_second": len(reads) / (time.perf_counter() - start_read),
                })
            stage["user_cpu_seconds_cumulative"] = resource.getrusage(resource.RUSAGE_SELF).ru_utime
            stage["peak_rss_macos_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            last = size
            report["stages"].append(stage)
            (AUDIT / "performance/results.json").write_text(json.dumps(report, indent=2) + "\n")
            print(size, round(duration, 2), round(stage["correlation_ms"]), flush=True)


if __name__ == "__main__":
    hardware = subprocess.check_output(["sysctl", "-n", "hw.model", "hw.memsize", "hw.ncpu"], text=True)
    report = {"hardware": hardware.splitlines(), "seed": SEED, "stages": [],
              "transport": "FastAPI TestClient ASGI, no TCP",
              "dataset": "independent synthetic AWS/API findings without shared identifiers",
              "read_mix": "Findings list and risk summary alternating"}
    with tempfile.TemporaryDirectory(prefix="aegis-load-") as directory:
        run(directory, report)
