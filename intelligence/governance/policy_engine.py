"""Configurable deterministic adaptive governance policy engine."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from intelligence.threat_intelligence.risk_scoring import RiskLevel


class PolicyDecisionType(str, Enum):
    """Deterministic governance policy outcomes."""

    ALLOW = "ALLOW"
    WARN = "WARN"
    REQUIRE_INVESTIGATION = "REQUIRE_INVESTIGATION"
    REQUIRE_HUMAN_APPROVAL = "REQUIRE_HUMAN_APPROVAL"
    BLOCK = "BLOCK"


class GovernancePolicyConfig(BaseModel):
    """Configurable thresholds for deterministic governance evaluation."""

    model_config = ConfigDict(extra="forbid")

    min_confidence_for_auto_advisory: float = Field(default=0.7, ge=0.0, le=1.0)
    high_risk_threshold: float = Field(default=50.0, ge=0.0, le=100.0)
    critical_risk_threshold: float = Field(default=75.0, ge=0.0, le=100.0)


class PolicyEvaluationResult(BaseModel):
    """Structured output of deterministic governance policy evaluation."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str = Field(..., min_length=1)
    decision: PolicyDecisionType
    approval_required: bool
    execution_allowed: bool = False
    reasons: list[str] = Field(default_factory=list)


def evaluate_governance_policy(
    finding_id: str,
    risk_score: float,
    risk_level: RiskLevel,
    confidence: float,
    verification_passed: bool,
    remediation_impact: str = "MEDIUM",
    resource_criticality: str = "MEDIUM",
    approval_status: str | None = None,
    config: GovernancePolicyConfig | None = None,
) -> PolicyEvaluationResult:
    """Evaluate deterministic governance policy for a finding.

    A critical finding with insufficient evidence must never authorize remediation.
    """
    cfg = config or GovernancePolicyConfig()
    reasons: list[str] = []

    if approval_status == "REJECTED":
        reasons.append("Human reviewer rejected the requested remediation.")
        return PolicyEvaluationResult(
            finding_id=finding_id,
            decision=PolicyDecisionType.BLOCK,
            approval_required=True,
            execution_allowed=False,
            reasons=reasons,
        )

    if not verification_passed or confidence < cfg.min_confidence_for_auto_advisory:
        if not verification_passed:
            reasons.append("Evidence/claim verification failed or is incomplete.")
        if confidence < cfg.min_confidence_for_auto_advisory:
            reasons.append(
                f"Finding confidence ({confidence:.2f}) is below threshold "
                f"({cfg.min_confidence_for_auto_advisory:.2f})."
            )
        return PolicyEvaluationResult(
            finding_id=finding_id,
            decision=PolicyDecisionType.REQUIRE_INVESTIGATION,
            approval_required=True,
            execution_allowed=False,
            reasons=reasons,
        )

    is_high_impact = remediation_impact.upper() == "HIGH"
    is_critical_asset = resource_criticality.upper() == "CRITICAL"

    if (
        risk_level in {RiskLevel.CRITICAL, RiskLevel.HIGH}
        or risk_score >= cfg.high_risk_threshold
        or is_high_impact
        or is_critical_asset
    ):
        reasons.append(
            f"Risk={risk_level.value} ({risk_score}), criticality={resource_criticality}, "
            f"remediation_impact={remediation_impact}."
        )
        if approval_status == "APPROVED":
            reasons.append("Explicit human approval recorded (simulation/advisory only in Day 7).")
            return PolicyEvaluationResult(
                finding_id=finding_id,
                decision=PolicyDecisionType.ALLOW,
                approval_required=False,
                execution_allowed=False,
                reasons=reasons,
            )
        if approval_status == "EXPIRED":
            reasons.append("Prior human approval expired; fresh approval is required.")
        else:
            reasons.append("Human approval is required before remediation.")
        return PolicyEvaluationResult(
            finding_id=finding_id,
            decision=PolicyDecisionType.REQUIRE_HUMAN_APPROVAL,
            approval_required=True,
            execution_allowed=False,
            reasons=reasons,
        )

    if risk_level == RiskLevel.MEDIUM:
        reasons.append(f"Verified MEDIUM risk ({risk_score}); advisory warning issued.")
        return PolicyEvaluationResult(
            finding_id=finding_id,
            decision=PolicyDecisionType.WARN,
            approval_required=False,
            execution_allowed=False,
            reasons=reasons,
        )

    reasons.append(f"Verified LOW risk ({risk_score}); allowed as advisory.")
    return PolicyEvaluationResult(
        finding_id=finding_id,
        decision=PolicyDecisionType.ALLOW,
        approval_required=False,
        execution_allowed=False,
        reasons=reasons,
    )
