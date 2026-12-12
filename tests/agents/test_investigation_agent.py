"""Unit tests for investigation_agent."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import MagicMock

from intelligence.agents.investigation_agent import investigation_agent
from intelligence.llm.ollama_client import OllamaClient, OllamaConnectionError
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import RerankedResultItem


def _finding() -> FindingInput:
    return FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="HIGH",
        description="Public access enabled.",
        confidence=0.9,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": True},
    )


def _evidence() -> RerankedResultItem:
    return RerankedResultItem(
        chunk_id="AWS-S3-0001",
        document_id="DOC-1",
        content="Enable Block Public Access.",
        source_category=SourceCategory.AWS,
        document_title="S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        rrf_score=0.03,
        rerank_score=5.0,
    )


def test_investigation_agent_success() -> None:
    """Investigation agent should produce grounded analysis with valid citations."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": "AWS-1",
            "summary": "S3 bucket allows public access.",
            "observed_facts": ["public_access is true"],
            "potential_impact": "Unauthorized data exposure.",
            "evidence_citations": [
                {
                    "chunk_id": "AWS-S3-0001",
                    "document_id": "DOC-1",
                    "document_title": "S3 Security",
                    "source_url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
                    "section": None,
                    "page_number": None,
                }
            ],
            "recommendations": ["Enable Block Public Access."],
            "limitations": [],
            "approval_required": True,
        }
    )

    out = investigation_agent(
        {"findings": [_finding()], "retrieved_evidence": [_evidence()]},
        client=mock_client,
    )
    assert len(out["investigations"]) == 1
    assert out["investigations"][0].finding_id == "AWS-1"
    assert out["node_errors"] == []


def test_investigation_agent_fallback_on_ollama_failure() -> None:
    """Ollama failure should yield safe fallback analysis without inventing citations."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = OllamaConnectionError("Connection refused")

    out = investigation_agent(
        {"findings": [_finding()], "retrieved_evidence": [_evidence()]},
        client=mock_client,
    )
    assert len(out["investigations"]) == 1
    assert out["investigations"][0].evidence_citations == []
    assert out["investigations"][0].approval_required is True
    assert len(out["node_errors"]) == 1
