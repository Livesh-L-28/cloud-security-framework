"""Validate concurrent appends and rollback in a disposable PostgreSQL container."""
import json
import os
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier
from uuid import uuid4

import psycopg2
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backend.service import _record_audit_event
from database.audit_chain import verify_chain
from database.models import AuditChainHeadORM, AuditEventORM


def docker(*args, **kwargs):
    return subprocess.check_output(["docker", *args], text=True, **kwargs).strip()


def main():
    password = secrets.token_urlsafe(24)
    container = docker(
        "run", "--rm", "--detach", "--pull", "never", "--name", f"aegis-remediation-{uuid4().hex[:10]}",
        "--publish", "127.0.0.1::5432", "--env", "POSTGRES_PASSWORD", "postgres:16-alpine",
        env={**os.environ, "POSTGRES_PASSWORD": password},
    )
    try:
        port = int(docker("port", container, "5432/tcp").rsplit(":", 1)[1])
        deadline = time.monotonic() + 35
        while True:
            try:
                conn = psycopg2.connect(host="127.0.0.1", port=port, user="postgres", password=password)
                conn.close()
                break
            except psycopg2.OperationalError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.25)
        url = f"postgresql+psycopg2://postgres:{password}@127.0.0.1:{port}/postgres"
        os.environ["DATABASE_URL"] = url
        command.upgrade(Config("alembic.ini"), "head")
        if "--performance" in sys.argv or "--performance-before" in sys.argv:
            before = "--performance-before" in sys.argv
            subprocess.run([sys.executable, "evaluation/production_remediation/performance_check.py",
                            "evaluation/production_remediation/postgres_performance_"
                            + ("before.json" if before else "after.json")],
                           env={**os.environ,"PYTHONPATH":".","AEGIS_TEST_LEGACY_READS":"1" if before else "0"},
                           check=True)
            return
        engine = create_engine(url, pool_size=25, max_overflow=0)
        session = sessionmaker(engine)

        def event(db, key):
            _record_audit_event(db, key, "fixture", "TEST_APPEND", "TEST_ONLY", "TEST_ONLY")

        def inspect():
            with session() as db:
                rows = list(db.scalars(select(AuditEventORM)))
                head = db.get(AuditChainHeadORM, 1)
                return len(rows), verify_chain(rows, head.event_hash)

        summary = []
        for n in (2, 5, 10, 25):
            start = time.monotonic()
            barrier = Barrier(n)

            def append(i):
                barrier.wait(timeout=20)
                with session.begin() as db:
                    event(db, f"synthetic-{n}-{i}")

            with ThreadPoolExecutor(max_workers=n) as pool:
                list(pool.map(append, range(n)))
            count, issues = inspect()
            summary.append(dict(writers=n, committed_total=count, issues=issues, elapsed_ms=(time.monotonic()-start)*1000))
        with session() as db:
            event(db, "explicit-rollback")
            db.rollback()
        rolled_back = inspect()
        env = {**os.environ, "PYTHONPATH": ".", "DATABASE_URL": url}
        lost = subprocess.run(
            [sys.executable, "-c", """import os
from backend.service import _record_audit_event
from database.session import SessionLocal
db = SessionLocal()
_record_audit_event(db, "worker-loss", "fixture", "TEST_APPEND", "TEST_ONLY", "TEST_ONLY")
os._exit(37)
"""],
            env=env, check=False,
        )
        with session.begin() as db:
            event(db, "worker-recovery")
        print(json.dumps(dict(tiers=summary, rollback=rolled_back, worker_exit=lost.returncode,
                              after_worker_recovery=inspect()), indent=2))
    finally:
        docker("stop", container)


if __name__ == "__main__":
    main()
