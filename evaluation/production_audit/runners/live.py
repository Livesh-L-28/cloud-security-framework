"""Synthetic HTTP smoke tests through the real FastAPI app and Ollama runtime."""
import hashlib
import json
import os
import secrets
import shutil
import tempfile
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from time import perf_counter
from uuid import uuid4

AUDIT = Path(__file__).resolve().parents[1]
SUITE = os.getenv("AEGIS_AUDIT_SUITE", "smoke")
if SUITE not in {"smoke", "workflow", "recovery"}:
    raise ValueError("Unknown audit suite")
CASES = AUDIT / f"datasets/{SUITE}.json"


def append(path, record):
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, default=str) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def main(directory):
    os.environ.update(
        DATABASE_URL=f"sqlite:///{directory}/smoke.db",
        JWT_SECRET_KEY=secrets.token_urlsafe(48),
        AWS_EC2_METADATA_DISABLED="true",
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
    )
    if os.getenv("AEGIS_AUDIT_PREIMPORT") == "1":
        from sentence_transformers import CrossEncoder, SentenceTransformer

        if os.getenv("AEGIS_AUDIT_RETRIEVAL_DEVICE") == "cpu":
            # Audit-only device selection after imports, leaving Torch internals intact.
            def cpu_device(_model):
                return "cpu"

            SentenceTransformer.get_device_name = cpu_device
            CrossEncoder.get_device_name = cpu_device

    from fastapi.testclient import TestClient
    from sqlalchemy import select

    from backend.auth import hash_password
    from backend.main import app
    from database.models import AuditEventORM, UserORM
    from database.session import SessionLocal
    from intelligence.agents import graph
    from intelligence.llm.ollama_client import OllamaClient

    repeat = os.getenv("AEGIS_AUDIT_PREIMPORT") == "1"
    output_name = f"{SUITE}_preimport" if repeat else SUITE
    result_path = AUDIT / f"raw_responses/{output_name}.jsonl"
    dataset_hash = hashlib.sha256(CASES.read_bytes()).hexdigest()
    baseline_cwd = Path.cwd()
    completed = {}
    if result_path.exists():
        for line in result_path.read_text().splitlines():
            row = json.loads(line)
            if row["dataset_sha256"] == dataset_hash and (row["live_outputs"] or row["case"] in {"W19", "W20", "R01"}):
                completed[row["case"]] = row
    attempts = []
    active = {}
    own_generate = OllamaClient.generate

    @wraps(own_generate)
    def capture(self, *args, **kwargs):
        start = perf_counter()
        record = {"model": self.model, "args": args, "kwargs": kwargs}
        try:
            output = own_generate(self, *args, **kwargs)
            record["output"] = output
            return output
        except Exception as error:
            record["error"] = str(error)
            raise
        finally:
            record["ms"] = (perf_counter() - start) * 1000
            with_output = "output" in record
            attempts.append(with_output)
            append(AUDIT / "raw_responses/ollama_calls.jsonl", {**active, **record})

    OllamaClient.generate = capture

    def instrument(name, function):
        @wraps(function)
        def traced(state, *args, **kwargs):
            start = perf_counter()
            started = datetime.now(timezone.utc)
            output = {}
            error = None
            try:
                output = function(state, *args, **kwargs)
                return output
            except Exception as exc:
                error = str(exc)
                raise
            finally:
                append(AUDIT / "agent_traces/nodes.jsonl", {
                    **active, "node": name, "started": started.isoformat(),
                    "finished": datetime.now(timezone.utc).isoformat(),
                    "ms": (perf_counter() - start) * 1000,
                    "input_keys": sorted(state), "output_keys": sorted(output),
                    "output_counts": {key: len(value) for key, value in output.items()
                                      if isinstance(value, (list, dict))},
                    "retry": state.get("investigation_retries", 0),
                    "error": error, "node_errors": output.get("node_errors", []),
                    "status": "FAIL" if error or output.get("node_errors") else "PASS",
                })
        return traced

    for name in ("cloud_security_agent", "api_security_agent", "threat_correlation_agent",
                 "investigation_agent", "verification_agent", "governance_agent"):
        setattr(graph, name, instrument(name, getattr(graph, name)))

    password = secrets.token_urlsafe(24)
    with TestClient(app, raise_server_exceptions=False) as client:
        with SessionLocal() as db:
            db.add(UserORM(username="audit-analyst", password_hash=hash_password(password),
                           role="ANALYST", is_active=True))
            db.commit()
        login = client.post("/api/auth/login", json={"username": "audit-analyst", "password": password})
        assert login.status_code == 200, login.status_code
        headers = {"Authorization": f'Bearer {login.json()["access_token"]}'}
        selected = os.getenv("AEGIS_AUDIT_CASES", "").split(",")
        for case in json.loads(CASES.read_text()):
            key = case["id"]
            if (selected != [""] and key not in selected) or key in completed:
                continue
            attempt = str(uuid4())
            active.update(case=key, attempt=attempt, dataset_sha256=dataset_hash, suite=SUITE,
                          retrieval_device=os.getenv("AEGIS_AUDIT_RETRIEVAL_DEVICE", "auto"),
                          retrieval_preimport=repeat)
            attempts.clear()
            rows = case.get("findings", [case])
            ids = []
            ingested_codes = []
            for n, row in enumerate(rows):
                finding_id = f"AUDIT-SYNTHETIC-{key}" + (f"-{n+1}" if len(rows) > 1 else "")
                payload = {k: v for k, v in row.items() if k not in {"id", "required"}}
                defaults = dict(finding_id=finding_id, resource_id=f"synthetic-{key.lower()}-{n+1}",
                                severity="MEDIUM", confidence=0.8, account_id="123456789012",
                                is_synthetic=True, timestamp="2026-12-09T12:00:00Z")
                ingested = client.post("/api/findings", json={**defaults, **payload}, headers=headers)
                ids.append(finding_id)
                ingested_codes.append(ingested.status_code)
            if case.get("duplicate"):
                ingested_codes.append(client.post("/api/findings", json={**defaults, **payload},
                                                  headers=headers).status_code)
            start = perf_counter()
            environment_before = {k: os.environ.get(k) for k in case.get("runtime", {})}
            try:
                os.environ.update(case.get("runtime", {}))
                if case.get("index_fault"):
                    fixture_root = Path(directory) / key
                    fixture_indexes = fixture_root / "knowledge_base" / "indexes"
                    shutil.copytree(baseline_cwd/"knowledge_base/indexes",fixture_indexes)
                    fault = case["index_fault"]
                    if fault == "missing_faiss":
                        (fixture_indexes/"faiss/index.faiss").unlink()
                    elif fault == "corrupt_bm25":
                        (fixture_indexes/"bm25/corpus_chunks.jsonl").write_text("broken isolated corpus row")
                    os.chdir(fixture_root)
                analyzed = client.post("/api/analyze", json={"finding_ids": ids}, headers=headers)
            finally:
                os.chdir(baseline_cwd)
                for name, previous in environment_before.items():
                    if previous is None:
                        os.environ.pop(name, None)
                    else:
                        os.environ[name] = previous
            elapsed = (perf_counter() - start) * 1000
            details = [client.get(f"/api/findings/{fid}", headers=headers) for fid in ids]
            persisted = [item.json() if item.status_code == 200 else item.text for item in details]
            with SessionLocal() as db:
                audit_events = list(db.scalars(select(AuditEventORM.action).where(
                    AuditEventORM.target_id.in_(ids)
                )))
            record = {
                **active, "ingest_http": ingested_codes, "analyze_http": analyzed.status_code,
                "detail_http": [item.status_code for item in details], "analysis_ms": elapsed,
                "live_outputs": sum(attempts), "inference_attempts": len(attempts),
                "analyze": analyzed.json() if analyzed.status_code == 200 else analyzed.text,
                "persisted": persisted[0] if len(persisted) == 1 else persisted,
                "audit_actions": audit_events, "required": case["required"],
            }
            append(result_path, record)
            print(key, record["analyze_http"], record["live_outputs"], round(elapsed), flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-audit-") as directory:
        main(directory)
