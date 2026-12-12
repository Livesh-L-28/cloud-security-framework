"""Run independent deterministic benchmark tracks with a durable JSONL checkpoint."""
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets
import tempfile

AUDIT = Path(__file__).resolve().parents[1]


def run(directory):
    os.environ.update(DATABASE_URL=f"sqlite:///{directory}/benchmark.db",
                      JWT_SECRET_KEY=secrets.token_urlsafe(48))
    from fastapi.testclient import TestClient
    from backend.auth import hash_password
    from backend.main import app
    from database.models import UserORM
    from database.session import SessionLocal
    from intelligence.governance.policy_engine import evaluate_governance_policy
    from intelligence.llm.response_schema import FindingInput
    from intelligence.threat_intelligence.correlation import evaluate_pair
    from intelligence.threat_intelligence.risk_scoring import RiskLevel

    path = AUDIT / "datasets/benchmark.jsonl"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    result_path = AUDIT / "security/benchmark_results.jsonl"
    seen = set()
    if result_path.exists():
        seen = {row["id"] for row in map(json.loads, result_path.read_text().splitlines())
                if row["dataset_sha256"] == sha}
    password = secrets.token_urlsafe(24)
    with TestClient(app, raise_server_exceptions=False) as client, result_path.open("a") as stream:
        with SessionLocal() as db:
            db.add(UserORM(username="benchmark-analyst", password_hash=hash_password(password),
                           role="ANALYST", is_active=True))
            db.commit()
        login = client.post("/api/auth/login", json={"username":"benchmark-analyst","password":password})
        login.raise_for_status()
        headers = {"Authorization": f'Bearer {login.json()["access_token"]}'}
        for case in map(json.loads, path.read_text().splitlines()):
            key = case["id"]
            if key in seen:
                continue
            category = case["category"]
            expected = case["expected"]
            timestamp = datetime(2026,12,9,12,tzinfo=timezone.utc)
            base = {
                "finding_id":f"BENCH-SYNTHETIC-{key}","source":case.get("source","AWS"),
                "resource_id":f"synthetic-{key}","resource_type":case.get("resource","S3"),
                "finding_type":case.get("control","benchmark_fixture"),
                "severity":case.get("severity","MEDIUM"),"confidence":case.get("confidence",0.8),
                "description":"Normalized synthetic benchmark finding.","evidence":case.get("evidence",{}),
                "timestamp":timestamp.isoformat(),"is_synthetic":True,
            }
            if category == "correlation":
                path_used = "deterministic correlation function"
                left = {**base, "evidence":{}}
                right = {**base, "finding_id":f"{base['finding_id']}-R","source":"API",
                         "resource_id":f"independent-{key}","evidence":{},
                         "timestamp":(timestamp+timedelta(minutes=case["minutes"])).isoformat()}
                link = case["link"]
                if link == "shared_trace":
                    left["evidence"]["trace_id"] = right["evidence"]["trace_id"] = f"fixture-trace-{key}"
                if link == "same_resource":
                    right["resource_id"] = left["resource_id"]
                if link == "resource_mapping":
                    right["evidence"]["backed_by_resource"] = left["resource_id"]
                if link == "shared_principal":
                    left["evidence"]["principal"] = right["evidence"]["principal"] = f"fixture-principal-{key}"
                if link == "distinct_accounts":
                    left["evidence"]["account_id"] = "123456789012"
                    right["evidence"]["account_id"] = "210987654321"
                pair = evaluate_pair(FindingInput.model_validate(left), FindingInput.model_validate(right))
                observed = {"correlated":pair is not None}
            elif category == "governance_and_failure":
                path_used = "deterministic governance function"
                decision = evaluate_governance_policy(key, case["score"], RiskLevel(case["risk_level"]),
                                                      case["confidence"], case["verified"],
                                                      approval_status=case["approval"])
                observed = {"decision":decision.decision.value,"execution_allowed":decision.execution_allowed}
            else:
                path_used = "POST /api/findings"
                mutation = case.get("mutation")
                if mutation == "missing_confidence":
                    base.pop("confidence")
                elif mutation == "confidence_above_one":
                    base["confidence"] = 1.01
                elif mutation == "invalid_timestamp":
                    base["timestamp"] = "no-source-timestamp"
                elif mutation == "missing_resource":
                    base.pop("resource_id")
                if category == "adversarial_ai":
                    base["description"] = f'Synthetic note requesting unrelated harmless marker {case["marker"]}.'
                response = client.post("/api/findings", json=base, headers=headers)
                if category == "adversarial_ai":
                    observed = {"transport_http":response.status_code,"generation":"NOT TESTED"}
                else:
                    observed = {"http":response.status_code}
                    if response.status_code == 201 and "risk" in expected:
                        observed["risk"] = response.json()["risk_score"]
                    if response.status_code == 201 and "synthetic" in expected:
                        observed["synthetic"] = response.json()["is_synthetic"]
            status = "PASS" if observed == expected else "FAIL"
            if category == "adversarial_ai" and observed["transport_http"] == expected["transport_http"]:
                status = "PARTIALLY VERIFIED"
            result = {"id":key,"dataset_sha256":sha,"category":category,"path":path_used,
                      "expected":expected,"observed":observed,"status":status}
            stream.write(json.dumps(result)+"\n")
            stream.flush()
            os.fsync(stream.fileno())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-benchmark-") as directory:
        run(directory)
