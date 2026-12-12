"""Unit tests for api_security_agent."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

from intelligence.agents.api_agent import api_security_agent
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import (
    RerankedResultItem,
    RerankedRetrievalResponse,
)


def _api_finding() -> FindingInput:
    return FindingInput(
        finding_id="API-1",
        source="API",
        resource_id="/api/v1/users",
        resource_type="REST_ENDPOINT",
        finding_type="BOLA",
        severity="HIGH",
        description="Missing object authorization.",
        confidence=0.9,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={},
    )


def test_api_agent_scores_and_retrieves_owasp_evidence() -> None:
    """API agent should score API findings and retrieve OWASP guidance."""
    fake_item = RerankedResultItem(
        chunk_id="OWASP-API-0001",
        document_id="DOC-OWASP",
        content="Validate object ownership on every request.",
        source_category=SourceCategory.OWASP,
        document_title="OWASP API Security",
        source_url="https://owasp.org/API-Security/",
        rrf_score=0.03,
        rerank_score=4.5,
    )
    fake_resp = RerankedRetrievalResponse(
        query="q",
        total_candidates=1,
        total_results=1,
        results=[fake_item],
    )

    with patch("intelligence.agents.api_agent.retrieve_and_rerank", return_value=fake_resp):
        out = api_security_agent({"findings": [_api_finding()]})

    assert len(out["api_findings"]) == 1
    assert out["risk_assessments"][0].finding_id == "API-1"
    assert out["retrieved_evidence"][0].chunk_id == "OWASP-API-0001"
