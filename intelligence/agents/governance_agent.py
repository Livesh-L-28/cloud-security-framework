"""Node 6: Deterministic Adaptive Governance Agent (never auto-executes AWS actions)."""

from __future__ import annotations

from typing import Any

from intelligence.agents.state import (
    GovernanceAction,
    GovernanceDecision,
    InvestigationStatus,
    SecurityGraphState,
)
from intelligence.governance.policy_engine import (
    PolicyDecisionType,
    evaluate_governance_policy,
)
from intelligence.threat_intelligence.correlation import IncidentStatus


def governance_agent(state: SecurityGraphState) -> dict[str, Any]:
    """Produce deterministic governance decisions using Day 7 policy engine."""
    assessments = state.get("risk_assessments", [])
    incidents = state.get("correlated_incidents", [])
    statuses = state.get("investigation_statuses")
    findings = {f.finding_id: f for f in state.get("findings", [])}

    incident_finding_ids: set[str] = set()
    for inc in incidents:
        if inc.incident_status == IncidentStatus.NEEDS_INVESTIGATION:
            incident_finding_ids.update(inc.related_finding_ids)

    decisions: list[GovernanceDecision] = []
    for ra in assessments:
        in_incident = ra.finding_id in incident_finding_ids
        finding = findings.get(ra.finding_id)
        confidence = finding.confidence if finding is not None else (ra.confidence_score / 100.0)

        verification_passed = (
            statuses.get(ra.finding_id) == InvestigationStatus.VERIFIED
            if statuses is not None else state.get("verification_passed", False)
        )
        policy_res = evaluate_governance_policy(
            finding_id=ra.finding_id,
            risk_score=ra.risk_score,
            risk_level=ra.risk_level,
            confidence=confidence,
            verification_passed=verification_passed,
            remediation_impact="HIGH" if in_incident else "MEDIUM",
        )

        if policy_res.decision == PolicyDecisionType.REQUIRE_INVESTIGATION:
            action = GovernanceAction.NEEDS_VERIFICATION
        elif policy_res.decision in {
            PolicyDecisionType.REQUIRE_HUMAN_APPROVAL,
            PolicyDecisionType.BLOCK,
        }:
            action = GovernanceAction.HUMAN_APPROVAL_REQUIRED
        else:
            action = GovernanceAction.ADVISORY_ONLY

        decisions.append(
            GovernanceDecision(
                finding_id=ra.finding_id,
                risk_level=ra.risk_level,
                action_recommended=action,
                approval_required=verification_passed and policy_res.approval_required,
                policy_reason=" ".join(policy_res.reasons),
                execution_allowed=False,
            )
        )

    return {"governance_decisions": decisions}
