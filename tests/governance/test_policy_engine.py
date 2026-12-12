"""Unit tests for policy_engine.py."""

from __future__ import annotations

from intelligence.governance.policy_engine import (
    PolicyDecisionType,
    evaluate_governance_policy,
)
from intelligence.threat_intelligence.risk_scoring import RiskLevel


def test_critical_and_high_risk_governance() -> None:
    """Verified CRITICAL/HIGH findings require human approval."""
    res = evaluate_governance_policy(
        finding_id="AWS-1",
        risk_score=90.5,
        risk_level=RiskLevel.CRITICAL,
        confidence=0.95,
        verification_passed=True,
    )
    assert res.decision == PolicyDecisionType.REQUIRE_HUMAN_APPROVAL
    assert res.approval_required is True
    assert res.execution_allowed is False


def test_critical_finding_with_insufficient_evidence_requires_investigation() -> None:
    """Critical finding without verified evidence must not authorize remediation."""
    res = evaluate_governance_policy(
        finding_id="AWS-1",
        risk_score=90.5,
        risk_level=RiskLevel.CRITICAL,
        confidence=0.95,
        verification_passed=False,
    )
    assert res.decision == PolicyDecisionType.REQUIRE_INVESTIGATION
    assert res.approval_required is True
    assert res.execution_allowed is False


def test_approval_statuses_affect_policy_deterministically() -> None:
    """REJECTED -> BLOCK, EXPIRED -> REQUIRE_HUMAN_APPROVAL, APPROVED -> ALLOW (no live exec)."""
    rejected = evaluate_governance_policy(
        "AWS-1", 80.0, RiskLevel.CRITICAL, 0.9, True, approval_status="REJECTED"
    )
    assert rejected.decision == PolicyDecisionType.BLOCK

    expired = evaluate_governance_policy(
        "AWS-1", 80.0, RiskLevel.CRITICAL, 0.9, True, approval_status="EXPIRED"
    )
    assert expired.decision == PolicyDecisionType.REQUIRE_HUMAN_APPROVAL

    approved = evaluate_governance_policy(
        "AWS-1", 80.0, RiskLevel.CRITICAL, 0.9, True, approval_status="APPROVED"
    )
    assert approved.decision == PolicyDecisionType.ALLOW
    assert approved.execution_allowed is False
