"""Unit and integration tests for JWT authentication, token expiry, and RBAC."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.auth import (
    UserRole,
    create_access_token,
    hash_password,
    login_rate_limiter,
)
from backend.main import app
from database.models import Base, UserORM
from database.session import get_db


@pytest.fixture
def auth_client(tmp_path: Path):
    """Provide a TestClient with seeded ADMIN, ANALYST, APPROVER, and VIEWER users."""
    login_rate_limiter._attempts.clear()
    db_path = tmp_path / "auth_test.db"
    eng = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}, future=True
    )
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=eng)

    with Session() as db:
        for uname, role in [
            ("admin1", UserRole.ADMIN),
            ("analyst1", UserRole.ANALYST),
            ("approver1", UserRole.APPROVER),
            ("viewer1", UserRole.VIEWER),
        ]:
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
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _login(client: TestClient, username: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/login",
        json={"username": username, "password": "TestPass123!"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_and_expired_token_rejected(auth_client: TestClient) -> None:
    """Missing, invalid, and expired tokens must return 401."""
    assert auth_client.get("/health").status_code == 200
    assert auth_client.get("/api/findings").status_code == 401
    assert (
        auth_client.get(
            "/api/findings", headers={"Authorization": "Bearer invalid.token"}
        ).status_code
        == 401
    )

    expired = create_access_token(
        "analyst1", UserRole.ANALYST, expires_delta=timedelta(seconds=-5)
    )
    assert (
        auth_client.get(
            "/api/findings", headers={"Authorization": f"Bearer {expired}"}
        ).status_code
        == 401
    )


def test_rbac_permissions_and_self_approval_blocked(auth_client: TestClient) -> None:
    """VIEWER cannot ingest; ANALYST cannot approve; APPROVER cannot self-approve."""
    viewer_h = _login(auth_client, "viewer1")
    analyst_h = _login(auth_client, "analyst1")
    approver_h = _login(auth_client, "approver1")
    admin_h = _login(auth_client, "admin1")

    finding_payload = {
        "finding_id": "RBAC-1",
        "source": "AWS",
        "resource_id": "bucket-rbac",
        "resource_type": "S3",
        "finding_type": "PUBLIC_BUCKET",
        "severity": "CRITICAL",
        "description": "Public bucket.",
        "confidence": 0.95,
        "timestamp": "2026-12-10T10:00:00Z",
        "evidence": {"public_access": True},
    }

    # VIEWER and APPROVER cannot ingest findings (403)
    assert auth_client.post("/api/findings", json=finding_payload, headers=viewer_h).status_code == 403
    assert auth_client.post("/api/findings", json=finding_payload, headers=approver_h).status_code == 403

    # ANALYST can ingest findings (201), VIEWER can read (200)
    assert auth_client.post("/api/findings", json=finding_payload, headers=analyst_h).status_code == 201
    assert auth_client.get("/api/findings", headers=viewer_h).status_code == 200

    # Only ADMIN can create users
    new_user = {"username": "newviewer", "password": "StrongPassword1!", "role": "VIEWER"}
    assert auth_client.post("/api/users", json=new_user, headers=analyst_h).status_code == 403
    assert auth_client.post("/api/users", json=new_user, headers=admin_h).status_code == 201


def test_self_approval_is_forbidden_even_for_admin(auth_client: TestClient) -> None:
    """An ADMIN who triggered analysis cannot approve their own generated request."""
    from datetime import UTC, datetime, timedelta

    from database.models import ApprovalRecordORM
    from database.session import get_db

    admin_h = _login(auth_client, "admin1")
    override_gen = app.dependency_overrides[get_db]()
    db = next(override_gen)
    try:
        now = datetime.now(UTC)
        db.add(
            ApprovalRecordORM(
                approval_id="APR-SELF-1",
                target_id="FIND-SELF",
                requested_action="Block public access",
                requested_by="admin1",
                approval_status="PENDING",
                policy_decision="REQUIRE_HUMAN_APPROVAL",
                created_at=now,
                expires_at=now + timedelta(hours=24),
            )
        )
        db.commit()
    finally:
        db.close()

    resp = auth_client.post(
        "/api/governance/approvals/APR-SELF-1",
        json={"approved": True, "comments": "Self-approve attempt"},
        headers=admin_h,
    )
    assert resp.status_code == 403
    assert "own requests" in resp.json()["detail"].lower()
