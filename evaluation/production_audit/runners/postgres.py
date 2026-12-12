"""Run migration and persistence checks in a disposable, image-cached PostgreSQL container."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
from uuid import uuid4

from evaluation.production_audit.runners.integrity import FIELDS, digest, verify

AUDIT = Path(__file__).resolve().parents[1]


def docker(*args, **options):
    return subprocess.check_output(["docker",*args],text=True,**options).strip()


def audit(report):
    password = secrets.token_urlsafe(24)
    name = f"aegis-audit-postgres-{uuid4().hex[:10]}"
    environment = {**os.environ,"POSTGRES_PASSWORD":password}
    container = docker("run","--rm","--detach","--pull","never","--name",name,
                       "--publish","127.0.0.1::5432","--env","POSTGRES_PASSWORD",
                       "postgres:16-alpine",env=environment)
    try:
        address = docker("port",container,"5432/tcp").splitlines()[0]
        port = int(address.rsplit(":",1)[1])
        import psycopg2
        deadline = time.monotonic()+35
        while True:
            try:
                with psycopg2.connect(host="127.0.0.1", port=port, user="postgres",
                                      password=password, dbname="postgres",connect_timeout=2) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute("SHOW server_version")
                        report["postgres_version"] = cursor.fetchone()[0]
                break
            except psycopg2.OperationalError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.4)
        os.environ.update(
            DATABASE_URL=f"postgresql+psycopg2://postgres:{password}@127.0.0.1:{port}/postgres",
            JWT_SECRET_KEY=secrets.token_urlsafe(48),
        )
        from alembic import command
        from alembic.config import Config
        from fastapi.testclient import TestClient
        from sqlalchemy import select, text
        from sqlalchemy.exc import IntegrityError
        from backend.auth import hash_password
        from backend.main import app
        from database.models import AuditEventORM, SecurityAnalysisORM, UserORM
        from database.session import SessionLocal, engine

        command.upgrade(Config("alembic.ini"),"head")
        user_password = secrets.token_urlsafe(24)
        with SessionLocal() as db:
            report["migration"] = db.scalar(text("SELECT version_num FROM alembic_version"))
            db.add(UserORM(username="pg-audit", password_hash=hash_password(user_password),
                           role="ANALYST",is_active=True))
            db.commit()
        payload = dict(source="AWS",resource_type="S3",finding_type="pg_fixture",
                       description="Synthetic PostgreSQL audit fixture.",severity="LOW",
                       confidence=0.8,timestamp="2026-12-09T12:00:00Z",is_synthetic=True)
        with TestClient(app,raise_server_exceptions=False) as client:
            token = client.post("/api/auth/login",json={"username":"pg-audit","password":user_password})
            token.raise_for_status()
            headers = {"Authorization":f'Bearer {token.json()["access_token"]}'}

            def ingest(index):
                resource = f"pg-audit-synthetic-{index}"
                return client.post("/api/findings",json={**payload,"resource_id":resource,
                                   "finding_id":resource},headers=headers).status_code

            report["initial"] = ingest(1)
            report["duplicate"] = ingest(1)
            with ThreadPoolExecutor(max_workers=5) as pool:
                report["parallel_ingest_http"] = list(pool.map(ingest,range(2,12)))
            engine.dispose()
            listed = client.get("/api/findings",headers=headers)
            report["after_reconnect"] = len(listed.json()) if listed.status_code == 200 else listed.status_code

        with SessionLocal() as db:
            records = []
            for item in db.scalars(select(AuditEventORM).order_by(AuditEventORM.id)):
                row = {key:getattr(item,key) for key in FIELDS}
                row["timestamp"] = row["timestamp"].astimezone(timezone.utc).isoformat()
                row["event_hash"] = item.event_hash
                records.append(row)
            report["audit_chain_after_parallel"] = verify(records)
            report["audit_events"] = len(records)
            report["audit_valid_row_hashes"] = sum(
                digest({key: row[key] for key in FIELDS}) == row["event_hash"] for row in records
            )
            history_fanout = Counter(row["previous_hash"] for row in records)
            report["audit_heads_with_multiple_successors"] = sum(
                count > 1 for count in history_fanout.values()
            )
            db.add(SecurityAnalysisORM(finding_id="synthetic-absent-finding",
                                       summary="Local referential integrity fixture",
                                       potential_impact="None"))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                report["orphan_rejected"] = True
            else:
                report["orphan_rejected"] = False
            report["session_usable_after_rollback"] = db.scalar(text("SELECT 1")) == 1
        engine.dispose()
        report["status"] = "PARTIALLY VERIFIED" if report["audit_chain_after_parallel"] else "FAIL"
    finally:
        docker("stop",container)


if __name__ == "__main__":
    result = {"status":"BLOCKED"}
    try:
        audit(result)
    finally:
        (AUDIT / "security/postgres.json").write_text(json.dumps(result,indent=2)+"\n")
