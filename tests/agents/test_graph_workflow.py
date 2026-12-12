"""Workflow tests for LangGraph routing, parallel execution, retries, and E2E."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

from intelligence.agents.graph import (
    route_after_verification,
    route_initial_branches,
    run_security_workflow,
)
from intelligence.agents.state import GovernanceAction
from intelligence.llm.ollama_client import OllamaClient, OllamaConnectionError
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import (
    RerankedResultItem,
    RerankedRetrievalResponse,
)


def _aws_finding() -> FindingInput:
    return FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Public access enabled.",
        confidence=0.95,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": True, "principal": "role/api-svc"},
    )


def _api_finding() -> FindingInput:
    return FindingInput(
        finding_id="API-1",
        source="API",
        resource_id="/api/v1/export",
        resource_type="REST_ENDPOINT",
        finding_type="BOLA",
        severity="HIGH",
        description="Missing object authorization.",
        confidence=0.9,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"backed_by_resource": "bucket-001", "principal": "role/api-svc"},
    )


def test_routing_logic() -> None:
    """Initial routing should fan out to active branches; verification should bound retries."""
    assert route_initial_branches({"findings": []}) == ["governance_agent"]
    assert set(route_initial_branches({"findings": [_aws_finding()]})) == {
        "threat_correlation_agent",
        "cloud_security_agent",
    }
    assert set(route_initial_branches({"findings": [_aws_finding(), _api_finding()]})) == {
        "threat_correlation_agent",
        "cloud_security_agent",
        "api_security_agent",
    }

    assert (
        route_after_verification(
            {"verification_passed": False, "investigation_retries": 0, "max_investigation_retries": 1}
        )
        == "investigation_agent"
    )
    assert (
        route_after_verification(
            {"verification_passed": False, "investigation_retries": 1, "max_investigation_retries": 1}
        )
        == "governance_agent"
    )
    assert route_after_verification({"verification_passed": True}) == "governance_agent"


def test_end_to_end_parallel_workflow_and_correlation() -> None:
    """E2E workflow should run AWS, API, and correlation in parallel and verify citations."""
    aws_item = RerankedResultItem(
        chunk_id="AWS-S3-0001",
        document_id="DOC-AWS",
        content="Enable Block Public Access.",
        source_category=SourceCategory.AWS,
        document_title="S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        rrf_score=0.03,
        rerank_score=5.0,
    )
    api_item = RerankedResultItem(
        chunk_id="OWASP-API-0001",
        document_id="DOC-OWASP",
        content="BOLA occurs when an API endpoint lacks object-level authorization.",
        source_category=SourceCategory.OWASP,
        document_title="OWASP API Security",
        source_url="https://owasp.org/API-Security/",
        rrf_score=0.03,
        rerank_score=4.5,
    )

    def _fake_retrieve(query, **kwargs):
        cat = kwargs.get("filters", {}).get("source_category")
        items = [aws_item] if cat == "AWS" else [api_item]
        return RerankedRetrievalResponse(
            query=query, total_candidates=1, total_results=1, results=items
        )

    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = [
        json.dumps(
            {
                "finding_id": "AWS-1",
                "summary": "Public access enabled.",
                "observed_facts": ["public_access is true"],
                "potential_impact": "Unknown.",
                "evidence_citations": [],
                "recommendations": [],
                "limitations": [],
                "approval_required": True,
            }
        ),
        json.dumps(
            {
                "finding_id": "API-1",
                "summary": "Missing object authorization.",
                "observed_facts": ["Missing object authorization."],
                "potential_impact": "Unknown.",
                "evidence_citations": [],
                "recommendations": [],
                "limitations": [],
                "approval_required": True,
            }
        ),
    ]

    with (
        patch("intelligence.agents.cloud_agent.retrieve_and_rerank", side_effect=_fake_retrieve),
        patch("intelligence.agents.api_agent.retrieve_and_rerank", side_effect=_fake_retrieve),
    ):
        final_state = run_security_workflow(
            [_aws_finding(), _api_finding()],
            llm_client=mock_client,
        )

    assert len(final_state["risk_assessments"]) == 2
    assert len(final_state["correlated_incidents"]) == 1
    assert final_state["verification_passed"] is True
    assert len(final_state["governance_decisions"]) == 2
    assert all(
        d.action_recommended == GovernanceAction.HUMAN_APPROVAL_REQUIRED
        and d.execution_allowed is False
        for d in final_state["governance_decisions"]
    )


def test_workflow_bounded_fallback_when_llm_unavailable() -> None:
    """Workflow should complete safely with fallback governance when Ollama is down."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = OllamaConnectionError("Offline")

    with patch(
        "intelligence.agents.cloud_agent.retrieve_and_rerank",
        side_effect=RuntimeError("No index"),
    ):
        final_state = run_security_workflow([_aws_finding()], llm_client=mock_client)

    assert final_state["verification_passed"] is False
    assert len(final_state["node_errors"]) >= 2
    assert final_state["governance_decisions"][0].approval_required is False
    assert final_state["governance_decisions"][0].execution_allowed is False
