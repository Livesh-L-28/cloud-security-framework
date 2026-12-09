"""Unit tests for FindingInput and SecurityAnalysis Pydantic schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from intelligence.llm.response_schema import (
    FindingInput,
    FindingSource,
    SecurityAnalysis,
    SeverityLevel,
)


def test_valid_aws_finding() -> None:
    """Valid AWS S3 finding should pass validation."""
    finding = FindingInput(
        finding_id="FIND-001",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="HIGH",
        description="Public access is enabled on the storage bucket.",
        confidence=0.95,
        timestamp="2026-12-09T10:00:00Z",
        evidence={"public_access": True},
    )
    assert finding.source == FindingSource.AWS
    assert finding.severity == SeverityLevel.HIGH
    assert finding.confidence == 0.95
    assert finding.evidence == {"public_access": True}


def test_valid_api_finding_without_aws_fields() -> None:
    """Valid API finding should not require AWS-specific fields or evidence."""
    finding = FindingInput(
        finding_id="API-101",
        source="API",
        resource_id="/api/v1/users",
        resource_type="REST_ENDPOINT",
        finding_type="MISSING_AUTH",
        severity="CRITICAL",
        description="Endpoint accepts unauthenticated requests.",
        confidence=0.88,
        timestamp="2026-12-09T10:05:00Z",
    )
    assert finding.source == FindingSource.API
    assert finding.evidence == {}


def test_invalid_severity() -> None:
    """Invalid severity value should raise ValidationError."""
    with pytest.raises(ValidationError):
        FindingInput(
            finding_id="FIND-002",
            source="AWS",
            resource_id="sg-123",
            resource_type="SECURITY_GROUP",
            finding_type="OPEN_INGRESS",
            severity="EXTREME",
            description="Ingress open to 0.0.0.0/0.",
            confidence=0.9,
            timestamp="2026-12-09T10:00:00Z",
        )


@pytest.mark.parametrize("bad_confidence", [-0.1, 1.05])
def test_invalid_confidence(bad_confidence: float) -> None:
    """Confidence outside [0.0, 1.0] should raise ValidationError."""
    with pytest.raises(ValidationError):
        FindingInput(
            finding_id="FIND-003",
            source="API",
            resource_id="/login",
            resource_type="REST_ENDPOINT",
            finding_type="RATE_LIMIT_MISSING",
            severity="MEDIUM",
            description="No rate limiting configured.",
            confidence=bad_confidence,
            timestamp="2026-12-09T10:00:00Z",
        )


def test_missing_required_fields() -> None:
    """Missing required fields should raise ValidationError."""
    with pytest.raises(ValidationError):
        FindingInput(
            finding_id="FIND-004",
            source="AWS",
        )  # type: ignore[call-arg]


def test_valid_security_analysis_schema() -> None:
    """Valid SecurityAnalysis payload should pass validation."""
    analysis = SecurityAnalysis(
        finding_id="FIND-001",
        summary="The S3 bucket allows public access.",
        observed_facts=["public_access is true"],
        potential_impact="Unauthorized users may read sensitive objects.",
        evidence_sources=["evidence.public_access", "description"],
        recommendations=["Enable S3 Block Public Access."],
        limitations=["Bucket policy and object sensitivity are not provided."],
        approval_required=True,
    )
    assert analysis.finding_id == "FIND-001"
    assert analysis.approval_required is True
