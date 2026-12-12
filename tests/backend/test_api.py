"""Integration tests for FastAPI backend endpoints and DB persistence."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.auth import UserRole, hash_password, login_rate_limiter
from backend.main import app
from database.models import Base, UserORM
from database.session import get_db
from intelligence.llm.ollama_client import OllamaClient
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import (
    RerankedResultItem,
    RerankedRetrievalResponse,
)


@pytest.fixture
def client(tmp_path: Path):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    login_rate_limiter._attempts.clear()
    db_path = tmp_path / "test_api.db"
    test_engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}, future=True
    )
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=test_engine)

    with TestingSessionLocal() as db:
        db.add(
            UserORM(
                username="analyst1",
                password_hash=hash_password("TestPass123!"),
                role=UserRole.ANALYST.value,
                is_active=True,
            )
        )
        db.add(
            UserORM(
                username="approver1",
                password_hash=hash_password("TestPass123!"),
                role=UserRole.APPROVER.value,
                is_active=True,
            )
        )
        db.commit()

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _aws_payload() -> dict:
    return {
        "finding_id": "AWS-API-TEST-1",
        "source": "AWS",
        "resource_id": "prod-bucket-01",
        "resource_type": "S3",
        "finding_type": "PUBLIC_BUCKET",
        "severity": "CRITICAL",
        "description": "Public access is enabled on prod-bucket-01.",
        "confidence": 0.95,
        "timestamp": "2026-12-10T10:00:00Z",
        "evidence": {"public_access": True},
        "principal": "role/api-export",
        "is_synthetic": True,
    }


def _api_payload() -> dict:
    return {
        "finding_id": "API-TEST-1",
        "source": "API",
        "resource_id": "/api/v1/export",
        "resource_type": "REST_ENDPOINT",
        "finding_type": "BOLA",
        "severity": "HIGH",
        "description": "API endpoint lacks object-level authorization.",
        "confidence": 0.90,
        "timestamp": "2026-12-10T10:00:00Z",
        "evidence": {},
        "principal": "role/api-export",
        "related_resource_id": "prod-bucket-01",
        "is_synthetic": True,
    }


def _auth_headers(client: TestClient, username: str) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"username": username, "password": "TestPass123!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health_and_validation_and_duplicate_handling(client: TestClient) -> None:
    """Health check, schema validation, and duplicate finding rejection should work."""
    assert client.get("/health").json() == {"status": "ok"}
    headers = _auth_headers(client, "analyst1")

    bad = client.post("/api/findings", json={"finding_id": "BAD"}, headers=headers)
    assert bad.status_code == 422

    r1 = client.post("/api/findings", json=_aws_payload(), headers=headers)
    assert r1.status_code == 201
    assert r1.json()["risk_level"] == "CRITICAL"

    dup = client.post("/api/findings", json=_aws_payload(), headers=headers)
    assert dup.status_code == 409


def test_full_backend_intelligence_approval_and_audit_flow(client: TestClient) -> None:
    """Ingest AWS+API findings, run LangGraph workflow, correlate, approve, and check audit."""
    analyst_h = _auth_headers(client, "analyst1")
    approver_h = _auth_headers(client, "approver1")
    assert client.post("/api/findings", json=_aws_payload(), headers=analyst_h).status_code == 201
    assert client.post("/api/findings", json=_api_payload(), headers=analyst_h).status_code == 201

    aws_item = RerankedResultItem(
        chunk_id="AWS-S3-0001",
        document_id="DOC-AWS",
        content="Enable S3 Block Public Access on prod-bucket-01 to prevent public access.",
        source_category=SourceCategory.AWS,
        document_title="S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        rrf_score=0.03,
        rerank_score=5.0,
    )
    api_item = RerankedResultItem(
        chunk_id="OWASP-API-0001",
        document_id="DOC-OWASP",
        content="BOLA occurs when an API endpoint lacks object-level authorization.",
        source_category=SourceCategory.OWASP,
        document_title="OWASP API Security",
        source_url="https://owasp.org/API-Security/",
        rrf_score=0.03,
        rerank_score=4.5,
    )

    def _fake_retrieve(query, **kwargs):
        cat = kwargs.get("filters", {}).get("source_category")
        items = [aws_item] if cat == "AWS" else [api_item]
        return RerankedRetrievalResponse(
            query=query, total_candidates=1, total_results=1, results=items
        )

    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = [
        json.dumps(dict(
            finding_id=payload["finding_id"], summary=payload["description"],
            observed_facts=[payload["description"]], potential_impact="Unknown.",
            evidence_citations=[], recommendations=[], approval_required=False,
        ))
        for payload in (_aws_payload(), _api_payload())
    ]

    with (
        patch("intelligence.agents.cloud_agent.retrieve_and_rerank", side_effect=_fake_retrieve),
        patch("intelligence.agents.api_agent.retrieve_and_rerank", side_effect=_fake_retrieve),
        patch("intelligence.agents.investigation_agent.OllamaClient", return_value=mock_client),
    ):
        analyze_resp = client.post("/api/analyze", json={}, headers=analyst_h)

    assert analyze_resp.status_code == 200
    body = analyze_resp.json()
    assert body["analyzed_findings"] == 2
    assert body["correlated_incidents"] == 1
    assert body["verification_passed"] is True

    summary = client.get("/api/risk-summary", headers=analyst_h).json()
    assert summary["total_findings"] == 2
    assert summary["aws_findings"] == 1
    assert summary["api_findings"] == 1

    incidents = client.get("/api/incidents", headers=analyst_h).json()
    assert len(incidents) == 1

    detail = client.get("/api/findings/AWS-API-TEST-1", headers=analyst_h)
    assert detail.status_code == 200
    assert detail.json()["analysis"] is not None
    assert detail.json()["governance"]["approval_required"] is True

    assert client.get("/api/findings/MISSING", headers=analyst_h).status_code == 404

    approvals = client.get("/api/governance/approvals", headers=approver_h).json()
    assert len(approvals) == 2
    apr_id = approvals[0]["approval_id"]

    rev = client.post(
        f"/api/governance/approvals/{apr_id}",
        json={"approved": True, "comments": "OK"},
        headers=approver_h,
    )
    assert rev.status_code == 200
    assert rev.json()["approval_status"] == "APPROVED"
    assert rev.json()["reviewer_identity"] == "approver1"

    # Re-reviewing already-approved request returns 409
    dup_rev = client.post(
        f"/api/governance/approvals/{apr_id}",
        json={"approved": False},
        headers=approver_h,
    )
    assert dup_rev.status_code == 409

    audit = client.get("/api/audit", headers=analyst_h).json()
    assert len(audit) >= 5

    outstanding = approvals[1]
    target_id = outstanding["target_id"]
    with (
        patch("intelligence.agents.cloud_agent.retrieve_and_rerank", side_effect=RuntimeError("Unavailable")),
        patch("intelligence.agents.api_agent.retrieve_and_rerank", side_effect=RuntimeError("Unavailable")),
    ):
        failed = client.post("/api/analyze", json={"finding_ids": [target_id]}, headers=analyst_h)
    assert failed.json()["investigation_statuses"][target_id] == "FAILED"
    assert failed.json()["verification_passed"] is False
    persisted = client.get(f"/api/findings/{target_id}", headers=analyst_h).json()
    assert persisted["analysis"]["investigation_status"] == "FAILED"
    assert persisted["governance"]["approval_required"] is False
    denied = client.post(
        f"/api/governance/approvals/{outstanding['approval_id']}",
        json={"approved": True},
        headers=approver_h,
    )
    assert denied.status_code == 403
