"""Regression checks for verified workflow outcomes."""

from unittest.mock import patch

from intelligence.agents.state import InvestigationStatus
from intelligence.agents.verification_agent import verification_agent
from intelligence.llm.grounded_service import GroundedSecurityAnalysis
from tests.agents.test_verification_agent import _finding


def test_empty_workflow_cannot_verify():
    assert verification_agent({})["verification_passed"] is False


def test_required_claims_and_verifier_exception_fail_closed():
    finding = _finding()
    inv = GroundedSecurityAnalysis(
        finding_id=finding.finding_id, summary=finding.description,
        potential_impact="Unknown.", approval_required=False,
    )
    state = {"findings": [finding], "investigations": [inv]}
    assert verification_agent(state)["verification_passed"] is False
    with patch("intelligence.agents.verification_agent.verify_analysis_claims", side_effect=RuntimeError):
        outcome = verification_agent(state)
    assert outcome["verification_passed"] is False
    assert outcome["investigation_statuses"][finding.finding_id] == InvestigationStatus.FAILED


def test_high_impact_assertion_is_not_supported_by_shared_words():
    finding = _finding()
    inv = GroundedSecurityAnalysis(
        finding_id=finding.finding_id, summary=finding.description, observed_facts=[finding.description],
        potential_impact="Public access establishes data exfiltration.", approval_required=True,
    )
    assert verification_agent({"findings": [finding], "investigations": [inv]})["verification_passed"] is False
