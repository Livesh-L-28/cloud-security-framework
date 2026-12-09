"""Unified Threat Intelligence engine combining scoring, correlation, and graph."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.response_schema import FindingInput, FindingSource
from intelligence.threat_intelligence.correlation import (
    CorrelatedIncident,
    correlate_findings,
)
from intelligence.threat_intelligence.knowledge_graph import SecurityKnowledgeGraph
from intelligence.threat_intelligence.risk_scoring import (
    RiskAssessment,
    RiskLevel,
    score_finding,
)


class ThreatIntelligenceResponse(BaseModel):
    """Unified output from the Day 5 Threat Intelligence engine."""

    model_config = ConfigDict(extra="forbid")

    total_findings: int = Field(..., ge=0)
    aws_finding_count: int = Field(..., ge=0)
    api_finding_count: int = Field(..., ge=0)
    risk_distribution: dict[str, int]
    risk_assessments: list[RiskAssessment]
    correlated_incidents: list[CorrelatedIncident]
    knowledge_graph_summary: dict[str, int]
    knowledge_graph: dict[str, Any]
    processed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


def analyze_findings(
    findings: list[FindingInput],
    time_window_seconds: int = 3600,
) -> ThreatIntelligenceResponse:
    """Validate findings, score risks, correlate incidents, and build knowledge graph."""
    validated = [
        f if isinstance(f, FindingInput) else FindingInput.model_validate(f)
        for f in findings
    ]

    assessments = [score_finding(f) for f in validated]
    incidents = correlate_findings(validated, time_window_seconds=time_window_seconds)

    graph = SecurityKnowledgeGraph()
    for f in validated:
        graph.add_finding(f)
    for inc in incidents:
        graph.add_incident(inc)

    dist = {level.value: 0 for level in RiskLevel}
    for a in assessments:
        dist[a.risk_level.value] += 1

    aws_count = sum(1 for f in validated if f.source == FindingSource.AWS)
    api_count = sum(1 for f in validated if f.source == FindingSource.API)

    return ThreatIntelligenceResponse(
        total_findings=len(validated),
        aws_finding_count=aws_count,
        api_finding_count=api_count,
        risk_distribution=dist,
        risk_assessments=assessments,
        correlated_incidents=incidents,
        knowledge_graph_summary=graph.summary(),
        knowledge_graph=graph.export_json(),
    )
