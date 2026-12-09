"""Integration tests for unified Threat Intelligence engine.py."""

from __future__ import annotations

from datetime import UTC, datetime

from intelligence.llm.response_schema import FindingInput
from intelligence.threat_intelligence.engine import analyze_findings


def _make_finding(
    fid: str,
    source: str,
    resource_id: str,
    severity: str = "HIGH",
    evidence: dict | None = None,
) -> FindingInput:
    return FindingInput(
        finding_id=fid,
        source=source,
        resource_id=resource_id,
        resource_type="S3" if source == "AWS" else "REST_ENDPOINT",
        finding_type="TEST_RULE",
        severity=severity,
        description=f"Synthetic {source} finding {fid}",
        confidence=0.9,
        timestamp=datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
        evidence=evidence or {},
    )


def test_engine_aws_only_and_api_only() -> None:
    """Engine should handle single-source AWS or API findings cleanly."""
    aws_resp = analyze_findings([_make_finding("AWS-1", "AWS", "bucket-1")])
    assert aws_resp.total_findings == 1
    assert aws_resp.aws_finding_count == 1
    assert aws_resp.api_finding_count == 0
    assert aws_resp.correlated_incidents == []

    api_resp = analyze_findings([_make_finding("API-1", "API", "/users", severity="LOW")])
    assert api_resp.total_findings == 1
    assert api_resp.api_finding_count == 1
    assert api_resp.risk_distribution["MEDIUM"] == 1


def test_engine_related_and_unrelated_findings() -> None:
    """Engine should correlate related AWS+API findings and leave unrelated ones separate."""
    f_aws = _make_finding(
        "AWS-1",
        "AWS",
        "bucket-001",
        severity="CRITICAL",
        evidence={"public_access": True, "principal": "role/api-svc"},
    )
    f_api = _make_finding(
        "API-1",
        "API",
        "/api/v1/export",
        severity="HIGH",
        evidence={"backed_by_resource": "bucket-001", "principal": "role/api-svc"},
    )
    f_unrelated = _make_finding("AWS-2", "AWS", "rds-999", severity="LOW")

    resp = analyze_findings([f_aws, f_api, f_unrelated])
    assert resp.total_findings == 3
    assert len(resp.correlated_incidents) == 1
    assert resp.correlated_incidents[0].related_finding_ids == ["API-1", "AWS-1"]
    assert resp.knowledge_graph_summary["node_count"] > 0
