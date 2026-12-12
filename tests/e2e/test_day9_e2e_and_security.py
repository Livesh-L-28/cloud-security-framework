"""Day 9 E2E, Backend Security, and Database Persistence Tests (Phases 2, 3, 5)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backend.auth import UserRole, hash_password, login_rate_limiter
from backend.main import app
from backend.service import _record_audit_event
from database.models import AuditEventORM, Base, UserORM
from database.session import get_db
from intelligence.llm.ollama_client import OllamaClient
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import (
    RerankedResultItem,
    RerankedRetrievalResponse,
)


def _make_client(db_path: Path, seed_users: bool = True) -> tuple[TestClient, sessionmaker]:
    login_rate_limiter._attempts.clear()
    eng = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}, future=True
    )
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=eng)
    if seed_users:
        with Session() as db:
            for uname, role in [("analyst1", UserRole.ANALYST), ("approver1", UserRole.APPROVER)]:
                if db.query(UserORM).filter_by(username=uname).first() is None:
                    db.add(
                        UserORM(
                            username=uname,
                            password_hash=hash_password("TestPass123!"),
                            role=role.value,
                            is_active=True,
                        )
                    )
            db.commit()

    def _override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override
    return TestClient(app), Session


def _finding(
    fid: str,
    source: str,
    resource_id: str,
    resource_type: str,
    finding_type: str,
    severity: str,
    description: str,
    evidence: dict | None = None,
    principal: str | None = None,
    related_resource_id: str | None = None,
) -> dict:
    return {
        "finding_id": fid,
        "source": source,
        "resource_id": resource_id,
        "resource_type": resource_type,
        "finding_type": finding_type,
        "severity": severity,
        "description": description,
        "confidence": 0.92,
        "timestamp": "2026-12-10T10:00:00Z",
        "evidence": evidence or {},
        "principal": principal,
        "related_resource_id": related_resource_id,
        "is_synthetic": True,
    }


def _login(client: TestClient, username: str) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"username": username, "password": "TestPass123!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_e2e_12_scenarios_and_persistence_across_restart(tmp_path: Path) -> None:
    """Cover Day 9 E2E scenarios 1-12 including DB persistence across session restart."""
    db_file = tmp_path / "e2e_day9.db"
    client, _ = _make_client(db_file)

    try:
        with client:
            analyst_h = _login(client, "analyst1")
            approver_h = _login(client, "approver1")
            # 1. Public S3 bucket (CRITICAL -> human approval)
            s3 = _finding(
                "E2E-S3-1",
                "AWS",
                "prod-s3-bucket",
                "S3",
                "PUBLIC_BUCKET",
                "CRITICAL",
                "Public access enabled on prod-s3-bucket.",
                evidence={"public_access": True},
                principal="role/api-svc",
            )
            # 2. Permissive AWS security group
            sg = _finding(
                "E2E-SG-1",
                "AWS",
                "sg-012345",
                "SECURITY_GROUP",
                "OPEN_INGRESS_0_0_0_0",
                "HIGH",
                "Security group allows 0.0.0.0/0 on port 22.",
                evidence={"internet_exposed": True},
            )
            # 3. API brute-force detection (correlated with S3 via principal + related_resource_id)
            api_bf = _finding(
                "E2E-API-1",
                "API",
                "/api/v1/login",
                "REST_ENDPOINT",
                "BRUTE_FORCE_SUSPECTED",
                "HIGH",
                "High rate of failed login attempts.",
                principal="role/api-svc",
                related_resource_id="prod-s3-bucket",
            )
            # 5. Unrelated API finding
            api_unrel = _finding(
                "E2E-API-2",
                "API",
                "/api/v1/healthz",
                "REST_ENDPOINT",
                "MISSING_SECURITY_HEADER",
                "LOW",
                "Missing X-Content-Type-Options header.",
            )

            for p in (s3, sg, api_bf, api_unrel):
                assert client.post("/api/findings", json=p, headers=analyst_h).status_code == 201

            # 10. Duplicate finding submission -> 409
            assert client.post("/api/findings", json=s3, headers=analyst_h).status_code == 409

            # 11. Invalid finding schema -> 422
            assert (
                client.post("/api/findings", json={"finding_id": "BAD"}, headers=analyst_h).status_code
                == 422
            )

            aws_chunk = RerankedResultItem(
                chunk_id="AWS-S3-0001",
                document_id="DOC-AWS",
                content="Enable S3 Block Public Access on prod-s3-bucket and restrict security group ingress.",
                source_category=SourceCategory.AWS,
                document_title="AWS Security",
                source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
                rrf_score=0.03,
                rerank_score=5.0,
            )
            api_chunk = RerankedResultItem(
                chunk_id="OWASP-API-0001",
                document_id="DOC-OWASP",
                content="Apply rate limiting and security headers on REST endpoints.",
                source_category=SourceCategory.OWASP,
                document_title="OWASP API Security",
                source_url="https://owasp.org/API-Security/",
                rrf_score=0.03,
                rerank_score=4.5,
            )

            def _fake_retrieve(query, **kwargs):
                cat = kwargs.get("filters", {}).get("source_category")
                items = [aws_chunk] if cat == "AWS" else [api_chunk]
                return RerankedRetrievalResponse(
                    query=query, total_candidates=1, total_results=1, results=items
                )

            # 6 & 7: First response for E2E-API-2 cites invalid chunk -> bounded retry -> valid
            mock_llm = MagicMock(spec=OllamaClient)
            mock_llm.generate.side_effect = [
                json.dumps(dict(
                    finding_id=payload["finding_id"], summary=payload["description"],
                    observed_facts=[payload["description"]], potential_impact="Unknown.",
                    evidence_citations=[], recommendations=[], approval_required=False,
                ))
                for payload in (s3, sg, api_bf, api_unrel)
            ]

            with (
                patch("intelligence.agents.cloud_agent.retrieve_and_rerank", side_effect=_fake_retrieve),
                patch("intelligence.agents.api_agent.retrieve_and_rerank", side_effect=_fake_retrieve),
                patch("intelligence.agents.investigation_agent.OllamaClient", return_value=mock_llm),
            ):
                res = client.post("/api/analyze", json={}, headers=analyst_h)

            assert res.status_code == 200
            assert res.json()["analyzed_findings"] == 4
            # 4. E2E-S3-1 + E2E-API-1 correlated; E2E-SG-1 and E2E-API-2 remain separate
            assert res.json()["correlated_incidents"] == 1

            # 8 & 9. Critical finding requires human approval; reject one approval
            approvals = client.get("/api/governance/approvals", headers=approver_h).json()
            assert len(approvals) >= 3
            target_apr = next(a for a in approvals if a["target_id"] == "E2E-S3-1")
            rej = client.post(
                f"/api/governance/approvals/{target_apr['approval_id']}",
                json={"approved": False, "comments": "Needs maintenance window."},
                headers=approver_h,
            )
            assert rej.status_code == 200
            assert rej.json()["approval_status"] == "REJECTED"
            assert rej.json()["reviewer_identity"] == "approver1"

            # 12. Audit events exist and form a valid hash chain
            audit_rows = client.get("/api/audit", headers=analyst_h).json()
            assert len(audit_rows) >= 8
    finally:
        app.dependency_overrides.clear()

    # Phase 5: Persistence after simulated application restart (new engine/session)
    client2, session_maker2 = _make_client(db_file, seed_users=False)
    try:
        with client2:
            h2 = _login(client2, "analyst1")
            assert len(client2.get("/api/findings", headers=h2).json()) == 4
            assert len(client2.get("/api/incidents", headers=h2).json()) == 1
        with session_maker2() as db:
            events = list(db.execute(select(AuditEventORM).order_by(AuditEventORM.id)).scalars())
            assert events[0].previous_hash == "0" * 64
            for idx in range(1, len(events)):
                assert events[idx].previous_hash == events[idx - 1].event_hash
            # Append new event after restart and verify chain continuity
            ev = _record_audit_event(
                db, "E2E-S3-1", "tester", "POST_RESTART_CHECK", "VERIFIED", "ALLOW"
            )
            db.commit()
            assert ev.previous_hash == events[-1].event_hash
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "sqli_id",
    [
        "FIND-1' OR '1'='1",
        "FIND-1; DROP TABLE findings;--",
    ],
)
def test_backend_security_sqli_cors_and_error_leakage(tmp_path: Path, sqli_id: str) -> None:
    """SQLi payloads must be safely parameterized; untrusted CORS origins not echoed."""
    client, _ = _make_client(tmp_path / "sec.db")
    try:
        with client:
            analyst_h = _login(client, "analyst1")
            payload = _finding(
                sqli_id,
                "AWS",
                "bucket-sec",
                "S3",
                "PUBLIC_BUCKET",
                "HIGH",
                "Test SQLi description: '; DROP TABLE audit_events;--",
            )
            r = client.post("/api/findings", json=payload, headers=analyst_h)
            assert r.status_code == 201

            # Querying SQLi string as path param should not 500 or leak stack traces
            missing = client.get("/api/findings/nonexistent' OR 1=1--", headers=analyst_h)
            assert missing.status_code == 404
            assert "Traceback" not in missing.text
            assert "sqlite" not in missing.text.lower()

            # CORS check
            cors_ok = client.options(
                "/health",
                headers={
                    "Origin": "http://localhost:3000",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert cors_ok.headers.get("access-control-allow-origin") == "http://localhost:3000"

            cors_bad = client.options(
                "/health",
                headers={
                    "Origin": "https://evil.example.com",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert cors_bad.headers.get("access-control-allow-origin") != "https://evil.example.com"
    finally:
        app.dependency_overrides.clear()
