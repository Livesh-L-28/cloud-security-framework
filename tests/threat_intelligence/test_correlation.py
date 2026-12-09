"""Unit tests for correlation.py."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from intelligence.llm.response_schema import FindingInput
from intelligence.threat_intelligence.correlation import (
    IncidentStatus,
    correlate_findings,
)


def _finding(
    fid: str,
    source: str = "AWS",
    resource_id: str = "bucket-001",
    ts: datetime | None = None,
    evidence: dict | None = None,
    description: str = "Finding description",
) -> FindingInput:
    return FindingInput(
        finding_id=fid,
        source=source,
        resource_id=resource_id,
        resource_type="S3" if source == "AWS" else "REST_ENDPOINT",
        finding_type="TEST_RULE",
        severity="HIGH",
        description=description,
        confidence=0.9,
        timestamp=ts or datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
        evidence=evidence or {},
    )


def test_same_resource_correlation() -> None:
    """Findings on the same resource_id should correlate with NEEDS_INVESTIGATION."""
    f1 = _finding("F-1", resource_id="bucket-001")
    f2 = _finding("F-2", resource_id="bucket-001")
    incidents = correlate_findings([f1, f2])
    assert len(incidents) == 1
    assert "SAME_RESOURCE" in incidents[0].relationship_types
    assert incidents[0].incident_status == IncidentStatus.NEEDS_INVESTIGATION


def test_api_to_aws_resource_and_shared_identity() -> None:
    """API finding mapped to AWS resource + shared identity should correlate."""
    f1 = _finding(
        "AWS-1",
        source="AWS",
        resource_id="bucket-001",
        evidence={"principal": "role/api-reader"},
    )
    f2 = _finding(
        "API-1",
        source="API",
        resource_id="/api/v1/files",
        evidence={"backed_by_resource": "bucket-001", "principal": "role/api-reader"},
    )
    incidents = correlate_findings([f1, f2])
    assert len(incidents) == 1
    assert "API_TO_AWS_RESOURCE" in incidents[0].relationship_types
    assert "SHARED_IDENTITY" in incidents[0].relationship_types


def test_no_correlation_for_unrelated_or_similar_descriptions_or_time_only() -> None:
    """Unrelated findings with identical descriptions and timestamps must NOT correlate."""
    ts = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    f1 = _finding("F-1", resource_id="bucket-A", ts=ts, description="Public access enabled")
    f2 = _finding("F-2", resource_id="bucket-B", ts=ts, description="Public access enabled")
    assert correlate_findings([f1, f2]) == []


def test_contextual_account_match_respects_time_window() -> None:
    """Account-only match outside time window should not correlate."""
    t1 = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    t2 = t1 + timedelta(hours=5)
    f1 = _finding("F-1", resource_id="res-1", ts=t1, evidence={"account_id": "111122223333"})
    f2 = _finding("F-2", resource_id="res-2", ts=t2, evidence={"account_id": "111122223333"})
    assert correlate_findings([f1, f2], time_window_seconds=3600) == []
