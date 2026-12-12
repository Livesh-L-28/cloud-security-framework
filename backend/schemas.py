"""Pydantic request and response schemas for the FastAPI backend."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.auth import UserRole


class LoginRequest(BaseModel):
    """Request body for POST /api/auth/login."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """JWT login response."""

    access_token: str
    token_type: str = "bearer"
    username: str
    role: UserRole


class UserCreateRequest(BaseModel):
    """Request body for ADMIN-only user creation."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=8)
    role: UserRole


class AnalyzeRequest(BaseModel):
    """Request body for POST /api/analyze."""

    model_config = ConfigDict(extra="forbid")

    finding_ids: list[str] = Field(
        default_factory=list,
        description="Optional specific finding IDs to analyze; if empty, analyzes all stored findings.",
    )


class ApprovalActionRequest(BaseModel):
    """Request body for POST /api/governance/approvals/{approval_id}.

    Reviewer identity is always derived from the verified JWT, never from the body.
    """

    model_config = ConfigDict(extra="forbid")

    approved: bool
    comments: str = ""


class FindingListItem(BaseModel):
    """Bounded finding list projection."""

    finding_id: str
    source: str
    resource_id: str
    resource_type: str
    finding_type: str
    severity: str
    confidence: float
    timestamp: datetime
    is_synthetic: bool = False
    risk_score: float | None = None
    risk_level: str | None = None


class FindingResponse(FindingListItem):
    """Full finding record for ingest and detail responses."""

    description: str
    evidence: dict[str, Any]
    principal: str | None = None
    account_id: str | None = None
    related_resource_id: str | None = None


class FindingPage(BaseModel):
    items: list[FindingListItem]
    total: int


class FindingDetailResponse(BaseModel):
    """Detailed view of a finding with its latest analysis and governance decision."""

    finding: FindingResponse
    analysis: dict[str, Any] | None = None
    governance: dict[str, Any] | None = None


class RiskSummaryResponse(BaseModel):
    """Aggregated risk counts across stored findings."""

    total_findings: int
    aws_findings: int
    api_findings: int
    synthetic_findings: int
    risk_distribution: dict[str, int]
