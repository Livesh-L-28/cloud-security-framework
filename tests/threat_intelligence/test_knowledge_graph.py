"""Unit tests for knowledge_graph.py."""

from __future__ import annotations

from datetime import UTC, datetime

from intelligence.llm.response_schema import FindingInput
from intelligence.threat_intelligence.correlation import (
    CorrelatedIncident,
    IncidentStatus,
)
from intelligence.threat_intelligence.knowledge_graph import SecurityKnowledgeGraph


def test_knowledge_graph_nodes_edges_queries_and_export() -> None:
    """Graph should create unique nodes/edges, answer queries, and export JSON."""
    f1 = FindingInput(
        finding_id="F-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Public S3 bucket.",
        confidence=0.95,
        timestamp=datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
        evidence={"account_id": "111122223333", "principal": "role/api-reader"},
    )
    inc = CorrelatedIncident(
        incident_id="INC-001",
        related_finding_ids=["F-1", "F-2"],
        relationship_types=["SAME_RESOURCE"],
        correlation_reasons=["Shared resource"],
        confidence=0.85,
        incident_status=IncidentStatus.NEEDS_INVESTIGATION,
    )

    kg = SecurityKnowledgeGraph()
    kg.add_finding(f1)
    kg.add_finding(f1)  # Duplicate add should not duplicate nodes/edges
    kg.add_incident(inc)

    assert kg.get_findings_for_resource("bucket-001") == ["F-1"]
    assert kg.get_findings_for_identity("role/api-reader") == ["F-1"]
    assert kg.get_resources_affected_by_findings() == ["bucket-001"]
    assert kg.get_findings_for_incident("INC-001") == ["F-1"]

    exported = kg.export_json()
    assert "nodes" in exported
    assert "links" in exported
    assert len(exported["nodes"]) == kg.summary()["node_count"]
