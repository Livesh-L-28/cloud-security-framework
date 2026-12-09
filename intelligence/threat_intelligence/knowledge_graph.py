"""NetworkX-based Security Knowledge Graph for threat investigation."""

from __future__ import annotations

from enum import Enum
from typing import Any

import networkx as nx

from intelligence.llm.response_schema import FindingInput, FindingSource
from intelligence.threat_intelligence.correlation import CorrelatedIncident


class NodeType(str, Enum):
    """Supported security knowledge graph node types."""

    AWS_ACCOUNT = "AWS_ACCOUNT"
    IAM_ROLE = "IAM_ROLE"
    IAM_USER = "IAM_USER"
    S3_BUCKET = "S3_BUCKET"
    EC2_INSTANCE = "EC2_INSTANCE"
    SECURITY_GROUP = "SECURITY_GROUP"
    RDS_INSTANCE = "RDS_INSTANCE"
    API_ENDPOINT = "API_ENDPOINT"
    API_CLIENT = "API_CLIENT"
    SECURITY_FINDING = "SECURITY_FINDING"
    CORRELATED_INCIDENT = "CORRELATED_INCIDENT"


class EdgeType(str, Enum):
    """Supported security knowledge graph edge types."""

    CONTAINS = "CONTAINS"
    HAS_PERMISSION = "HAS_PERMISSION"
    EXPOSES = "EXPOSES"
    ACCESSES = "ACCESSES"
    AFFECTS = "AFFECTS"
    ASSOCIATED_WITH = "ASSOCIATED_WITH"
    RELATED_TO = "RELATED_TO"


_RESOURCE_TYPE_MAP: dict[str, NodeType] = {
    "S3": NodeType.S3_BUCKET,
    "S3_BUCKET": NodeType.S3_BUCKET,
    "IAM_ROLE": NodeType.IAM_ROLE,
    "IAM_USER": NodeType.IAM_USER,
    "EC2": NodeType.EC2_INSTANCE,
    "EC2_INSTANCE": NodeType.EC2_INSTANCE,
    "SECURITY_GROUP": NodeType.SECURITY_GROUP,
    "RDS": NodeType.RDS_INSTANCE,
    "RDS_INSTANCE": NodeType.RDS_INSTANCE,
    "REST_ENDPOINT": NodeType.API_ENDPOINT,
    "API_ENDPOINT": NodeType.API_ENDPOINT,
}


def _resolve_resource_node_type(finding: FindingInput) -> NodeType:
    key = finding.resource_type.upper()
    if key in _RESOURCE_TYPE_MAP:
        return _RESOURCE_TYPE_MAP[key]
    return (
        NodeType.API_ENDPOINT
        if finding.source == FindingSource.API
        else NodeType.S3_BUCKET
    )


class SecurityKnowledgeGraph:
    """Incremental NetworkX MultiDiGraph linking findings, resources, identities, and incidents."""

    def __init__(self) -> None:
        self.graph: nx.MultiDiGraph = nx.MultiDiGraph()

    def _add_node_once(self, node_id: str, node_type: NodeType, **attrs: Any) -> None:
        if not self.graph.has_node(node_id):
            self.graph.add_node(node_id, node_type=node_type.value, **attrs)

    def _add_edge_once(
        self,
        source: str,
        target: str,
        edge_type: EdgeType,
        finding_id: str | None = None,
        **attrs: Any,
    ) -> None:
        for _, _, data in self.graph.edges(source, data=True):
            if (
                data.get("edge_type") == edge_type.value
                and data.get("finding_id") == finding_id
                and self.graph.has_edge(source, target)
            ):
                for existing in self.graph.get_edge_data(source, target).values():
                    if (
                        existing.get("edge_type") == edge_type.value
                        and existing.get("finding_id") == finding_id
                    ):
                        return
        self.graph.add_edge(
            source,
            target,
            edge_type=edge_type.value,
            finding_id=finding_id,
            **attrs,
        )

    def add_finding(self, finding: FindingInput) -> None:
        """Add a validated finding and its evidence-backed entities/edges."""
        f_node = f"finding:{finding.finding_id}"
        self._add_node_once(
            f_node,
            NodeType.SECURITY_FINDING,
            finding_id=finding.finding_id,
            severity=finding.severity.value,
            source=finding.source.value,
        )

        res_type = _resolve_resource_node_type(finding)
        r_node = f"resource:{finding.resource_id}"
        self._add_node_once(
            r_node,
            res_type,
            resource_id=finding.resource_id,
            resource_type=finding.resource_type,
        )
        self._add_edge_once(f_node, r_node, EdgeType.AFFECTS, finding_id=finding.finding_id)

        ev = finding.evidence or {}
        account_id = ev.get("account_id")
        if isinstance(account_id, str) and account_id.strip():
            acc_node = f"account:{account_id.strip()}"
            self._add_node_once(acc_node, NodeType.AWS_ACCOUNT, account_id=account_id.strip())
            self._add_edge_once(acc_node, r_node, EdgeType.CONTAINS, finding_id=finding.finding_id)

        principal = ev.get("principal") or ev.get("iam_principal") or ev.get("client_id")
        if isinstance(principal, str) and principal.strip():
            p_str = principal.strip()
            p_type = (
                NodeType.API_CLIENT
                if finding.source == FindingSource.API
                else (NodeType.IAM_ROLE if "role" in p_str.lower() else NodeType.IAM_USER)
            )
            p_node = f"identity:{p_str}"
            self._add_node_once(p_node, p_type, identity_id=p_str)
            self._add_edge_once(
                f_node, p_node, EdgeType.ASSOCIATED_WITH, finding_id=finding.finding_id
            )
            self._add_edge_once(p_node, r_node, EdgeType.ACCESSES, finding_id=finding.finding_id)

        mapped_res = (
            ev.get("backed_by_resource")
            or ev.get("aws_resource_id")
            or ev.get("target_resource_id")
        )
        if isinstance(mapped_res, str) and mapped_res.strip():
            m_node = f"resource:{mapped_res.strip()}"
            self._add_node_once(m_node, NodeType.S3_BUCKET, resource_id=mapped_res.strip())
            self._add_edge_once(r_node, m_node, EdgeType.ACCESSES, finding_id=finding.finding_id)

    def add_incident(self, incident: CorrelatedIncident) -> None:
        """Add a CorrelatedIncident node and link it to its related findings."""
        inc_node = f"incident:{incident.incident_id}"
        self._add_node_once(
            inc_node,
            NodeType.CORRELATED_INCIDENT,
            incident_id=incident.incident_id,
            status=incident.incident_status.value,
            confidence=incident.confidence,
        )
        for fid in incident.related_finding_ids:
            f_node = f"finding:{fid}"
            if self.graph.has_node(f_node):
                self._add_edge_once(f_node, inc_node, EdgeType.RELATED_TO, finding_id=fid)

    def get_findings_for_resource(self, resource_id: str) -> list[str]:
        """Return finding IDs affecting the given resource_id."""
        r_node = f"resource:{resource_id}"
        if not self.graph.has_node(r_node):
            return []
        findings: set[str] = set()
        for src, _, data in self.graph.in_edges(r_node, data=True):
            if data.get("edge_type") == EdgeType.AFFECTS.value:
                fid = self.graph.nodes[src].get("finding_id")
                if fid:
                    findings.add(fid)
        return sorted(findings)

    def get_findings_for_identity(self, identity_id: str) -> list[str]:
        """Return finding IDs associated with the given identity_id."""
        p_node = f"identity:{identity_id}"
        if not self.graph.has_node(p_node):
            return []
        findings: set[str] = set()
        for src, _, data in self.graph.in_edges(p_node, data=True):
            if data.get("edge_type") == EdgeType.ASSOCIATED_WITH.value:
                fid = self.graph.nodes[src].get("finding_id")
                if fid:
                    findings.add(fid)
        return sorted(findings)

    def get_resources_affected_by_findings(self) -> list[str]:
        """Return all resource_ids that have at least one AFFECTS edge."""
        resources: set[str] = set()
        for _, dst, data in self.graph.edges(data=True):
            if data.get("edge_type") == EdgeType.AFFECTS.value:
                rid = self.graph.nodes[dst].get("resource_id")
                if rid:
                    resources.add(rid)
        return sorted(resources)

    def get_findings_for_incident(self, incident_id: str) -> list[str]:
        """Return finding IDs linked to the given incident_id."""
        inc_node = f"incident:{incident_id}"
        if not self.graph.has_node(inc_node):
            return []
        findings: set[str] = set()
        for src, _, data in self.graph.in_edges(inc_node, data=True):
            if data.get("edge_type") == EdgeType.RELATED_TO.value:
                fid = self.graph.nodes[src].get("finding_id")
                if fid:
                    findings.add(fid)
        return sorted(findings)

    def summary(self) -> dict[str, int]:
        """Return node and edge counts for the graph."""
        return {
            "node_count": self.graph.number_of_nodes(),
            "edge_count": self.graph.number_of_edges(),
        }

    def export_json(self) -> dict[str, Any]:
        """Export the knowledge graph in portable node-link JSON format."""
        return nx.node_link_data(self.graph, edges="links")
