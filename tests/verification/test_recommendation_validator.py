"""Unit tests for recommendation_validator.py."""

from __future__ import annotations

from datetime import UTC, datetime

from intelligence.llm.response_schema import FindingInput
from intelligence.verification.recommendation_validator import (
    RecommendationCategory,
    validate_recommendations,
)


def _public_s3_finding() -> FindingInput:
    return FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="HIGH",
        description="Public access enabled.",
        confidence=0.9,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": True},
    )


def test_rejects_ssec_for_public_s3_and_categorizes_valid_controls() -> None:
    """SSE-C should be flagged as invalid for public S3 access; valid controls categorized."""
    report = validate_recommendations(
        [
            "Enable server-side encryption with SSE-C to prevent public access.",
            "Enable S3 Block Public Access.",
            "Enable CloudTrail monitoring for S3 data events.",
        ],
        finding=_public_s3_finding(),
    )
    assert report.all_valid is False
    assert report.checks[0].is_valid is False
    assert report.checks[1].is_valid is True
    assert report.checks[1].category == RecommendationCategory.CONTAINMENT
    assert report.checks[2].category == RecommendationCategory.DETECTION
