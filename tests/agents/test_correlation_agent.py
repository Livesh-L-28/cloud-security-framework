"""Unit tests for threat_correlation_agent."""

from __future__ import annotations

from datetime import UTC, datetime

from intelligence.agents.correlation_agent import threat_correlation_agent
from intelligence.llm.response_schema import FindingInput


def test_correlation_agent_produces_incidents_and_graph() -> None:
    """Correlation agent should link related AWS+API findings in the knowledge graph."""
    ts = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)
    f1 = FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Public bucket.",
        confidence=0.95,
        timestamp=ts,
        evidence={"principal": "role/api-svc"},
    )
    f2 = FindingInput(
        finding_id="API-1",
        source="API",
        resource_id="/export",
        resource_type="REST_ENDPOINT",
        finding_type="BOLA",
        severity="HIGH",
        description="BOLA on export.",
        confidence=0.9,
        timestamp=ts,
        evidence={"backed_by_resource": "bucket-001", "principal": "role/api-svc"},
    )

    out = threat_correlation_agent({"findings": [f1, f2]})
    assert len(out["correlated_incidents"]) == 1
    assert out["knowledge_graph_summary"]["node_count"] > 0
    assert "nodes" in out["knowledge_graph"]
