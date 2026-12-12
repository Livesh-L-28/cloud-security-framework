"""Node 3: Threat Correlation Agent building incidents and knowledge graph."""

from __future__ import annotations

from typing import Any

from intelligence.agents.state import SecurityGraphState
from intelligence.threat_intelligence.correlation import correlate_findings
from intelligence.threat_intelligence.knowledge_graph import SecurityKnowledgeGraph


def threat_correlation_agent(state: SecurityGraphState) -> dict[str, Any]:
    """Correlate findings using deterministic rules and construct SecurityKnowledgeGraph."""
    findings = state.get("findings", [])
    incidents = correlate_findings(findings)

    graph = SecurityKnowledgeGraph()
    for finding in findings:
        graph.add_finding(finding)
    for incident in incidents:
        graph.add_incident(incident)

    return {
        "correlated_incidents": incidents,
        "knowledge_graph_summary": graph.summary(),
        "knowledge_graph": graph.export_json(),
    }
