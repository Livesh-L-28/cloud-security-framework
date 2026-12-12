"""Human-in-the-loop approval workflow for governance decisions."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from intelligence.governance.policy_engine import PolicyDecisionType


class ApprovalStatus(str, Enum):
    """Lifecycle states for human remediation approvals."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class ApprovalRecord(BaseModel):
    """Auditable human approval request and decision record."""

    model_config = ConfigDict(extra="forbid")

    approval_id: str = Field(..., min_length=1)
    target_id: str = Field(..., min_length=1, description="Finding ID or Incident ID.")
    requested_action: str = Field(..., min_length=1)
    requested_by: str = Field(..., min_length=1)
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    reviewer_identity: str | None = None
    review_timestamp: datetime | None = None
    reviewer_comments: str | None = None
    policy_decision: PolicyDecisionType
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(hours=24)
    )


def create_approval_request(
    target_id: str,
    requested_action: str,
    requested_by: str,
    policy_decision: PolicyDecisionType,
    ttl_hours: int = 24,
) -> ApprovalRecord:
    """Create a new PENDING approval request (never auto-approves)."""
    now = datetime.now(UTC)
    return ApprovalRecord(
        approval_id=f"APR-{uuid.uuid4().hex[:8].upper()}",
        target_id=target_id,
        requested_action=requested_action,
        requested_by=requested_by,
        approval_status=ApprovalStatus.PENDING,
        policy_decision=policy_decision,
        created_at=now,
        expires_at=now + timedelta(hours=ttl_hours),
    )


def check_expiration(
    record: ApprovalRecord,
    now: datetime | None = None,
) -> ApprovalRecord:
    """Transition a PENDING approval to EXPIRED if past expires_at."""
    current = now or datetime.now(UTC)
    if record.approval_status == ApprovalStatus.PENDING and current > record.expires_at:
        return record.model_copy(update={"approval_status": ApprovalStatus.EXPIRED})
    return record


def review_approval(
    record: ApprovalRecord,
    approved: bool,
    reviewer_identity: str,
    comments: str = "",
    now: datetime | None = None,
) -> ApprovalRecord:
    """Record a human reviewer's APPROVED or REJECTED decision."""
    if not reviewer_identity or not reviewer_identity.strip():
        raise ValueError("reviewer_identity cannot be empty.")

    checked = check_expiration(record, now=now)
    if checked.approval_status == ApprovalStatus.EXPIRED:
        raise ValueError("Cannot review an expired approval request.")
    if checked.approval_status != ApprovalStatus.PENDING:
        raise ValueError(f"Approval '{record.approval_id}' is already {checked.approval_status.value}.")

    return checked.model_copy(
        update={
            "approval_status": ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED,
            "reviewer_identity": reviewer_identity.strip(),
            "review_timestamp": now or datetime.now(UTC),
            "reviewer_comments": comments.strip() or None,
        }
    )
