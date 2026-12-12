"""Check the freshly built backend against local disposable deployment resources."""
import json
import os
import secrets
import subprocess
import tempfile
import time
from uuid import uuid4

import httpx


def docker(*args, **kwargs):
    return subprocess.check_output(["docker", *args], text=True, **kwargs).strip()


def wait_ready(container, expectation):
    port = docker("port", container, "8000/tcp").rsplit(":", 1)[1]
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            with httpx.Client(timeout=2) as client:
                live = client.get(f"http://127.0.0.1:{port}/health")
                ready = client.get(f"http://127.0.0.1:{port}/ready")
                if live.status_code == 200 and ready.status_code == expectation:
                    return {"health":live.status_code,"readiness":ready.status_code,"body":ready.json()}
        except httpx.HTTPError:
            pass
        if docker("inspect","--format","{{.State.Running}}",container) != "true":
            break
        time.sleep(1)
    raise RuntimeError(docker("logs",container)[-3000:])


def main():
    tag = "aegis-remediation-local:validation"
    name = f"aegis-remediation-test-{uuid4().hex[:10]}"
    pg = healthy = broken = None
    passwd = secrets.token_urlsafe(24)
    env = {**os.environ,"POSTGRES_PASSWORD":passwd,"JWT_SECRET_KEY":secrets.token_urlsafe(48)}
    defaults = ["--rm","--detach","--pull","never","--publish","127.0.0.1::8000","--env","JWT_SECRET_KEY"]
    docker("network","create",name)
    try:
        pg = docker("run","--rm","--detach","--pull","never","--network",name,"--network-alias","db",
                    "--env","POSTGRES_PASSWORD","postgres:16-alpine",env=env)
        deadline = time.monotonic() + 35
        while subprocess.run(["docker","exec",pg,"pg_isready","-U","postgres"],capture_output=True).returncode:
            if time.monotonic() > deadline:
                raise RuntimeError("Database startup timed out.")
            time.sleep(.5)
        env["DATABASE_URL"] = f"postgresql+psycopg2://postgres:{passwd}@db:5432/postgres"
        healthy = docker("run",*defaults,"--network",name,"--env","DATABASE_URL",tag,env=env)
        good = wait_ready(healthy,200)
        with tempfile.TemporaryDirectory(prefix="aegis-missing-index-") as directory:
            broken = docker("run",*defaults,"--mount",f"type=bind,src={directory},target=/app/knowledge_base/indexes,readonly",
                            tag,env=env)
            bad = wait_ready(broken,503)
            docker("stop",broken)
            broken = None
        print(json.dumps({"image":tag,"isolated_postgresql":good,"missing_index":bad},indent=2))
    finally:
        for container in (broken, healthy, pg):
            if container:
                docker("stop",container)
        docker("network","rm",name)


if __name__ == "__main__":
    main()
