"""Unit tests for cloud_security_agent."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

from intelligence.agents.cloud_agent import cloud_security_agent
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
        evidence={"public_access": True},
    )


def test_cloud_agent_scores_and_retrieves_aws_evidence() -> None:
    """Cloud agent should score AWS findings and collect reranked AWS evidence."""
    fake_item = RerankedResultItem(
        chunk_id="AWS-S3-0001",
        document_id="DOC-1",
        content="Enable Block Public Access.",
        source_category=SourceCategory.AWS,
        document_title="S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        rrf_score=0.03,
        rerank_score=5.0,
    )
    fake_resp = RerankedRetrievalResponse(
        query="q",
        total_candidates=1,
        total_results=1,
        results=[fake_item],
    )

    with patch("intelligence.agents.cloud_agent.retrieve_and_rerank", return_value=fake_resp):
        out = cloud_security_agent({"findings": [_aws_finding()]})

    assert len(out["aws_findings"]) == 1
    assert out["risk_assessments"][0].finding_id == "AWS-1"
    assert out["retrieved_evidence"][0].chunk_id == "AWS-S3-0001"
    assert out["node_errors"] == []


def test_cloud_agent_handles_retrieval_error_safely() -> None:
    """Retrieval exceptions should be captured in node_errors without crashing."""
    with patch(
        "intelligence.agents.cloud_agent.retrieve_and_rerank",
        side_effect=RuntimeError("Index missing"),
    ):
        out = cloud_security_agent({"findings": [_aws_finding()]})

    assert len(out["risk_assessments"]) == 1
    assert out["retrieved_evidence"] == []
    assert len(out["node_errors"]) == 1
