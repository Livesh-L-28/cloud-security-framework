"""Structured remediation planning and dry-run simulation (no AWS API calls)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from intelligence.governance.approval import ApprovalRecord, ApprovalStatus
from intelligence.llm.response_schema import FindingInput


class RemediationPlan(BaseModel):
    """Structured remediation plan separated from execution."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str = Field(..., min_length=1)
    root_cause: str = Field(..., min_length=1)
    recommended_action: str = Field(..., min_length=1)
    affected_resource: str = Field(..., min_length=1)
    expected_security_benefit: str = Field(..., min_length=1)
    potential_operational_impact: str = Field(..., min_length=1)
    prerequisites: list[str] = Field(default_factory=list)
    rollback_considerations: list[str] = Field(default_factory=list)
    required_approval: bool = True
    verification_steps: list[str] = Field(default_factory=list)


class RemediationSimulationResult(BaseModel):
    """Dry-run simulation result (Day 7 never calls live AWS APIs)."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str
    affected_resource: str
    simulated: bool = True
    executed_live: bool = False
    permitted: bool
    status_message: str


def build_remediation_plan(
    finding: FindingInput,
    recommended_action: str,
    required_approval: bool = True,
) -> RemediationPlan:
    """Create a structured RemediationPlan from a FindingInput."""
    return RemediationPlan(
        finding_id=finding.finding_id,
        root_cause=f"{finding.finding_type} on {finding.resource_type} ({finding.resource_id}).",
        recommended_action=recommended_action,
        affected_resource=finding.resource_id,
        expected_security_benefit="Reduces exposure and enforces least-privilege access controls.",
        potential_operational_impact=(
            "May break legitimate public or unauthenticated clients if dependencies are not audited first."
        ),
        prerequisites=[
            "Confirm whether any production traffic relies on current access configuration.",
            "Snapshot or export current policy/configuration before modification.",
        ],
        rollback_considerations=[
            "Restore the exported bucket/resource policy snapshot if legitimate traffic is disrupted."
        ],
        required_approval=required_approval,
        verification_steps=[
            "Re-run security scanner against the affected resource.",
            "Confirm expected application health checks pass.",
        ],
    )


def simulate_remediation(
    plan: RemediationPlan,
    approval: ApprovalRecord | None = None,
) -> RemediationSimulationResult:
    """Simulate remediation readiness without modifying any AWS or API resource."""
    if plan.required_approval and (
        approval is None or approval.approval_status != ApprovalStatus.APPROVED
    ):
        status = approval.approval_status.value if approval else "MISSING_APPROVAL"
        return RemediationSimulationResult(
            finding_id=plan.finding_id,
            affected_resource=plan.affected_resource,
            permitted=False,
            status_message=f"Simulation blocked: approval status is {status}.",
        )

    return RemediationSimulationResult(
        finding_id=plan.finding_id,
        affected_resource=plan.affected_resource,
        permitted=True,
        status_message=(
            f"Dry-run simulation succeeded for '{plan.affected_resource}': "
            f"would apply '{plan.recommended_action}' (no live AWS APIs called)."
        ),
    )
