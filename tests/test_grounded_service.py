"""Unit tests for grounded_service.py."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from intelligence.llm.grounded_service import (
    GroundedLLMError,
    GroundedSecurityAnalysis,
    analyze_with_evidence,
    build_grounded_prompt,
)
from intelligence.llm.ollama_client import OllamaClient
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import RerankedResultItem


def _evidence(cid: str = "AWS-S3-0001") -> RerankedResultItem:
    return RerankedResultItem(
        chunk_id=cid,
        document_id="AWS-S3-DOC",
        content="Enable S3 Block Public Access to prevent public exposure.",
        source_category=SourceCategory.AWS,
        document_title="Security in Amazon S3",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        section="Block Public Access",
        page_number=None,
        dense_rank=1,
        dense_score=0.9,
        bm25_rank=1,
        bm25_score=4.0,
        rrf_score=0.032,
        rerank_score=5.1,
    )


def test_build_grounded_prompt_includes_evidence() -> None:
    """Prompt should include retrieved chunk_id, source_url, and content."""
    prompt = build_grounded_prompt("How to block public S3?", [_evidence("AWS-S3-0001")])
    assert "AWS-S3-0001" in prompt
    assert "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html" in prompt
    assert "Enable S3 Block Public Access" in prompt


def test_analyze_with_evidence_valid_citations() -> None:
    """Valid citations matching retrieved chunk_ids should succeed."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "S3 Block Public Access prevents public bucket exposure.",
            "observed_facts": ["User asked about blocking public S3 access."],
            "potential_impact": "Public buckets can expose sensitive data.",
            "evidence_citations": [
                {
                    "chunk_id": "AWS-S3-0001",
                    "document_id": "AWS-S3-DOC",
                    "document_title": "Security in Amazon S3",
                    "source_url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
                    "section": "Block Public Access",
                    "page_number": None,
                }
            ],
            "recommendations": ["Enable S3 Block Public Access."],
            "limitations": [],
            "approval_required": False,
        }
    )

    result = analyze_with_evidence("How to block public S3?", [_evidence()], client=mock_client)
    assert isinstance(result, GroundedSecurityAnalysis)
    assert result.evidence_citations[0].chunk_id == "AWS-S3-0001"


def test_analyze_with_evidence_rejects_invalid_citation_and_retries() -> None:
    """Invented chunk_ids should be rejected and retried up to max_retries."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "Summary",
            "observed_facts": [],
            "potential_impact": "Impact",
            "evidence_citations": [
                {
                    "chunk_id": "FAKE-CHUNK-999",
                    "document_id": "FAKE-DOC",
                    "document_title": "Fake",
                    "source_url": "https://fake.example.com",
                    "section": None,
                    "page_number": None,
                }
            ],
            "recommendations": ["Fix"],
            "limitations": [],
            "approval_required": True,
        }
    )

    with pytest.raises(GroundedLLMError, match="Invalid citation chunk_id"):
        analyze_with_evidence("Query", [_evidence()], client=mock_client, max_retries=1)

    assert mock_client.generate.call_count == 2


def test_analyze_with_evidence_handles_missing_evidence() -> None:
    """Empty evidence list should still work when LLM reports limitations and no citations."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "Insufficient evidence to answer.",
            "observed_facts": [],
            "potential_impact": "Unknown without retrieved guidance.",
            "evidence_citations": [],
            "recommendations": ["Ingest relevant documentation."],
            "limitations": ["No retrieved evidence passages were provided."],
            "approval_required": True,
        }
    )

    result = analyze_with_evidence("Unknown topic", [], client=mock_client)
    assert result.evidence_citations == []
    assert len(result.limitations) == 1


def test_case_a_sufficient_evidence_cites_real_chunks() -> None:
    """Case A: Sufficient S3 evidence should yield citations, controls, and URLs."""
    evidence = [_evidence("AWS-S3-BLOCK-PUB-E1085B-0001")]
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "S3 buckets can become public via ACLs or bucket policies; Block Public Access prevents this.",
            "observed_facts": ["Query asks about S3 public access mechanisms and controls."],
            "potential_impact": "Unauthorized public read/write access to bucket objects.",
            "evidence_citations": [
                {
                    "chunk_id": "AWS-S3-BLOCK-PUB-E1085B-0001",
                    "document_id": "AWS-S3-DOC",
                    "document_title": "Security in Amazon S3",
                    "source_url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
                    "section": "Block Public Access",
                    "page_number": None,
                }
            ],
            "recommendations": ["Enable S3 Block Public Access at account and bucket levels."],
            "limitations": [],
            "approval_required": False,
        }
    )

    result = analyze_with_evidence(
        "How can an S3 bucket become publicly accessible, and what controls can prevent it?",
        evidence,
        client=mock_client,
    )
    assert len(result.evidence_citations) == 1
    assert result.evidence_citations[0].chunk_id == "AWS-S3-BLOCK-PUB-E1085B-0001"
    assert len(result.recommendations) >= 1


def test_case_b_insufficient_evidence_for_event_counts() -> None:
    """Case B: Queries about unavailable event counts must report limitations without inventing data."""
    evidence = [_evidence("AWS-S3-BLOCK-PUB-E1085B-0001")]
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "Access-event counts are unavailable in the supplied documentation.",
            "observed_facts": [],
            "potential_impact": "Cannot determine whether unauthorized downloads occurred.",
            "evidence_citations": [],
            "recommendations": ["Review S3 server access logs or CloudTrail data events."],
            "limitations": ["No access-event logs or download counts were provided."],
            "approval_required": True,
        }
    )

    result = analyze_with_evidence(
        "What is the exact number of unauthorized downloads from this S3 bucket?",
        evidence,
        client=mock_client,
    )
    assert result.evidence_citations == []
    assert len(result.limitations) >= 1


def test_def001_reconstructs_trusted_citation_and_strips_copied_content() -> None:
    """DEF-001 regression: copied 'content' in citation is stripped and metadata reconstructed."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "Enable S3 Block Public Access.",
            "observed_facts": ["Public access enabled."],
            "potential_impact": "Unauthorized read access.",
            "evidence_citations": [
                {
                    "chunk_id": "AWS-S3-0001",
                    "document_id": "LLM-MODIFIED-DOC",
                    "document_title": "LLM-MODIFIED-TITLE",
                    "source_url": "https://tampered.example.com",
                    "content": "Enable S3 Block Public Access to prevent public exposure.",
                }
            ],
            "recommendations": ["Enable S3 Block Public Access."],
            "limitations": [],
            "approval_required": True,
        }
    )

    result = analyze_with_evidence("How to block public S3?", [_evidence()], client=mock_client)
    assert result.evidence_citations[0].chunk_id == "AWS-S3-0001"
    # Trusted backend metadata is reconstructed, preventing LLM metadata tampering
    assert result.evidence_citations[0].document_id == "AWS-S3-DOC"
    assert (
        result.evidence_citations[0].source_url
        == "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html"
    )


def test_def001_rejects_malformed_non_dict_citation() -> None:
    """Malformed non-dict citation entries must be rejected cleanly without AttributeError."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": None,
            "summary": "Summary",
            "observed_facts": [],
            "potential_impact": "Impact",
            "evidence_citations": [["not-a-dict"]],
            "recommendations": [],
            "limitations": [],
            "approval_required": True,
        }
    )
    with pytest.raises(GroundedLLMError, match="Invalid citation"):
        analyze_with_evidence("Query", [_evidence()], client=mock_client, max_retries=0)
