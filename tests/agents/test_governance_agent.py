"""Unit tests for governance_agent."""

from __future__ import annotations

from intelligence.agents.governance_agent import governance_agent
from intelligence.agents.state import GovernanceAction
from intelligence.threat_intelligence.risk_scoring import calculate_risk_score


def test_governance_high_risk_requires_human_approval_and_disables_execution() -> None:
    """HIGH/CRITICAL findings require human approval and never allow auto-execution."""
    ra = calculate_risk_score("AWS-1", 95.0, 90.0, 80.0, 95.0)
    out = governance_agent(
        {
            "risk_assessments": [ra],
            "correlated_incidents": [],
            "verification_passed": True,
        }
    )
    dec = out["governance_decisions"][0]
    assert dec.action_recommended == GovernanceAction.HUMAN_APPROVAL_REQUIRED
    assert dec.approval_required is True
    assert dec.execution_allowed is False


def test_governance_low_risk_verified_is_advisory_only() -> None:
    """Verified LOW/MEDIUM findings without incidents are ADVISORY_ONLY."""
    ra = calculate_risk_score("API-1", 25.0, 20.0, 20.0, 80.0)
    out = governance_agent(
        {
            "risk_assessments": [ra],
            "correlated_incidents": [],
            "verification_passed": True,
        }
    )
    dec = out["governance_decisions"][0]
    assert dec.action_recommended == GovernanceAction.ADVISORY_ONLY
    assert dec.approval_required is False
    assert dec.execution_allowed is False


def test_governance_failed_verification_forces_needs_verification() -> None:
    """Failed verification cannot create an actionable approval."""
    ra = calculate_risk_score("API-1", 25.0, 20.0, 20.0, 80.0)
    out = governance_agent(
        {
            "risk_assessments": [ra],
            "correlated_incidents": [],
            "verification_passed": False,
        }
    )
    dec = out["governance_decisions"][0]
    assert dec.action_recommended == GovernanceAction.NEEDS_VERIFICATION
    assert dec.approval_required is False
    assert dec.execution_allowed is False
