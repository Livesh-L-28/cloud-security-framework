"""Unit and manual integration tests for OllamaClient and analyze_finding."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from intelligence.llm.llm_service import LLMServiceError, analyze_finding
from intelligence.llm.ollama_client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaEmptyResponseError,
    OllamaModelNotFoundError,
)
from intelligence.llm.response_schema import FindingInput, SecurityAnalysis


@pytest.fixture
def sample_aws_finding() -> FindingInput:
    """Return a valid synthetic AWS finding for tests."""
    return FindingInput(
        finding_id="FIND-001",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="HIGH",
        description="Public access is enabled on the storage bucket.",
        confidence=0.95,
        timestamp="2026-12-09T10:00:00Z",
        evidence={"public_access": True},
    )


def test_analyze_finding_valid_response(sample_aws_finding: FindingInput) -> None:
    """Valid JSON response from Ollama should return a validated SecurityAnalysis."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": "FIND-001",
            "summary": "S3 bucket bucket-001 has public access enabled.",
            "observed_facts": ["evidence.public_access is true"],
            "potential_impact": "Publicly exposed data could be read by unauthorized actors.",
            "evidence_sources": ["evidence.public_access", "description"],
            "recommendations": ["Enable S3 Block Public Access on bucket-001."],
            "limitations": ["No bucket contents or IAM policy details were provided."],
            "approval_required": True,
        }
    )

    result = analyze_finding(sample_aws_finding, client=mock_client)
    assert isinstance(result, SecurityAnalysis)
    assert result.finding_id == "FIND-001"
    assert result.approval_required is True
    mock_client.generate.assert_called_once()


def test_analyze_finding_malformed_json_retries_and_fails(
    sample_aws_finding: FindingInput,
) -> None:
    """Malformed JSON should retry up to max_retries and then raise LLMServiceError."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = "{not valid json"

    with pytest.raises(LLMServiceError, match="malformed JSON"):
        analyze_finding(sample_aws_finding, client=mock_client, max_retries=1)

    assert mock_client.generate.call_count == 2


def test_analyze_finding_wrong_finding_id(sample_aws_finding: FindingInput) -> None:
    """Mismatched finding_id in LLM output should raise LLMServiceError."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": "WRONG-999",
            "summary": "Summary",
            "observed_facts": ["fact"],
            "potential_impact": "impact",
            "evidence_sources": ["description"],
            "recommendations": ["fix"],
            "limitations": ["none"],
            "approval_required": False,
        }
    )

    with pytest.raises(LLMServiceError, match="Finding ID mismatch"):
        analyze_finding(sample_aws_finding, client=mock_client, max_retries=0)


def test_analyze_finding_ollama_unavailable(sample_aws_finding: FindingInput) -> None:
    """OllamaConnectionError should be wrapped in LLMServiceError."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = OllamaConnectionError("Connection refused")

    with pytest.raises(LLMServiceError, match="Ollama request failed"):
        analyze_finding(sample_aws_finding, client=mock_client)


def test_analyze_finding_missing_model(sample_aws_finding: FindingInput) -> None:
    """OllamaModelNotFoundError should be wrapped in LLMServiceError."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = OllamaModelNotFoundError("Model not found")

    with pytest.raises(LLMServiceError, match="Ollama request failed"):
        analyze_finding(sample_aws_finding, client=mock_client)


def test_analyze_finding_empty_response(sample_aws_finding: FindingInput) -> None:
    """OllamaEmptyResponseError should be wrapped in LLMServiceError."""
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.side_effect = OllamaEmptyResponseError("Empty response")

    with pytest.raises(LLMServiceError, match="Ollama request failed"):
        analyze_finding(sample_aws_finding, client=mock_client)


@pytest.mark.integration
def test_manual_ollama_integration(sample_aws_finding: FindingInput) -> None:
    """Manual integration test against the local Ollama service and llama3.2:3b."""
    result = analyze_finding(sample_aws_finding)
    assert isinstance(result, SecurityAnalysis)
    assert result.finding_id == sample_aws_finding.finding_id
    assert len(result.summary) > 0
