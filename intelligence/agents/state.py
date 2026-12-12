"""Shared typed state and governance models for the Day 6 LangGraph workflow."""

from __future__ import annotations

import operator
from enum import Enum
from typing import Annotated, Any, TypedDict

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.grounded_service import GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.retrieval_models import RerankedResultItem
from intelligence.threat_intelligence.correlation import CorrelatedIncident
from intelligence.threat_intelligence.risk_scoring import RiskAssessment, RiskLevel


class InvestigationStatus(str, Enum):
    """Server-owned investigation lifecycle."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED_UNVERIFIED = "COMPLETED_UNVERIFIED"
    VERIFIED = "VERIFIED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    FAILED = "FAILED"
    RETRY_EXHAUSTED = "RETRY_EXHAUSTED"


class GovernanceAction(str, Enum):
    """Deterministic governance action classifications."""

    HUMAN_APPROVAL_REQUIRED = "HUMAN_APPROVAL_REQUIRED"
    NEEDS_VERIFICATION = "NEEDS_VERIFICATION"
    ADVISORY_ONLY = "ADVISORY_ONLY"


class GovernanceDecision(BaseModel):
    """Deterministic governance decision for a single finding (never auto-executes)."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str = Field(..., min_length=1)
    risk_level: RiskLevel
    action_recommended: GovernanceAction
    approval_required: bool
    policy_reason: str = Field(..., min_length=1)
    execution_allowed: bool = Field(
        default=False,
        description="Always False in Day 6; automated remediation is disabled.",
    )


class SecurityGraphState(TypedDict, total=False):
    """Shared state passed across the six LangGraph agent nodes."""

    findings: list[FindingInput]
    aws_findings: list[FindingInput]
    api_findings: list[FindingInput]

    risk_assessments: Annotated[list[RiskAssessment], operator.add]
    retrieved_evidence: Annotated[list[RerankedResultItem], operator.add]
    node_errors: Annotated[list[str], operator.add]

    correlated_incidents: list[CorrelatedIncident]
    knowledge_graph_summary: dict[str, int]
    knowledge_graph: dict[str, Any]

    evidence_by_finding: Annotated[dict[str, list[RerankedResultItem]], operator.or_]
    retrieval_errors: Annotated[dict[str, str], operator.or_]
    investigations: list[GroundedSecurityAnalysis]
    investigation_statuses: dict[str, InvestigationStatus]
    verification_issues_by_finding: dict[str, list[str]]
    verification_passed: bool
    verification_issues: list[str]
    investigation_retries: int
    max_investigation_retries: int

    governance_decisions: list[GovernanceDecision]
