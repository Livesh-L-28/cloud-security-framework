"""Unit tests for approval.py and remediation.py."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from intelligence.governance.approval import (
    ApprovalStatus,
    check_expiration,
    create_approval_request,
    review_approval,
)
from intelligence.governance.policy_engine import PolicyDecisionType
from intelligence.governance.remediation import (
    build_remediation_plan,
    simulate_remediation,
)
from intelligence.llm.response_schema import FindingInput


def _finding() -> FindingInput:
    return FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Public access enabled.",
        confidence=0.95,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": True},
    )


def test_approval_lifecycle_pending_approved_rejected_expired() -> None:
    """Approval workflow should enforce PENDING -> APPROVED/REJECTED/EXPIRED."""
    req = create_approval_request(
        target_id="AWS-1",
        requested_action="Enable Block Public Access",
        requested_by="governance_agent",
        policy_decision=PolicyDecisionType.REQUIRE_HUMAN_APPROVAL,
        ttl_hours=1,
    )
    assert req.approval_status == ApprovalStatus.PENDING

    approved = review_approval(req, approved=True, reviewer_identity="sec-lead@corp.local")
    assert approved.approval_status == ApprovalStatus.APPROVED

    rejected = review_approval(req, approved=False, reviewer_identity="sec-lead@corp.local")
    assert rejected.approval_status == ApprovalStatus.REJECTED

    future = req.created_at + timedelta(hours=2)
    expired = check_expiration(req, now=future)
    assert expired.approval_status == ApprovalStatus.EXPIRED
    with pytest.raises(ValueError, match="expired"):
        review_approval(req, approved=True, reviewer_identity="sec-lead@corp.local", now=future)


def test_remediation_simulation_requires_approval_and_never_executes_live() -> None:
    """Remediation simulation should block without APPROVED and never execute live."""
    plan = build_remediation_plan(_finding(), "Enable S3 Block Public Access", required_approval=True)
    req = create_approval_request(
        "AWS-1",
        plan.recommended_action,
        "governance_agent",
        PolicyDecisionType.REQUIRE_HUMAN_APPROVAL,
    )

    blocked = simulate_remediation(plan, approval=req)
    assert blocked.permitted is False
    assert blocked.executed_live is False

    approved = review_approval(req, approved=True, reviewer_identity="sec-lead@corp.local")
    allowed = simulate_remediation(plan, approval=approved)
    assert allowed.permitted is True
    assert allowed.simulated is True
    assert allowed.executed_live is False
