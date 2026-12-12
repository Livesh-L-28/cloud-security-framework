"""Unit tests for verification_agent."""

from __future__ import annotations

from datetime import UTC, datetime

from intelligence.agents.verification_agent import verification_agent
from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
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


def test_verification_passes_for_valid_citations() -> None:
    """Verified observations and directly quoted guidance pass."""
    inv = GroundedSecurityAnalysis(
        finding_id="AWS-1",
        summary="Public access is enabled on bucket-001.",
        observed_facts=["public_access is true"],
        potential_impact="Unknown.",
        evidence_citations=[
            EvidenceCitation(
                chunk_id="AWS-S3-0001",
                document_id="DOC-1",
                document_title="S3 Security",
                source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
            )
        ],
        recommendations=["Enable Block Public Access."],
        limitations=[],
        approval_required=True,
    )
    out = verification_agent(
        {"findings": [_finding()], "investigations": [inv], "retrieved_evidence": [_evidence()]}
    )
    assert out["verification_passed"] is True
    assert out["verification_issues"] == []


def test_verification_flags_invalid_citation_and_unsupported_breach_claim() -> None:
    """Unknown chunk_ids and unsupported breach claims should fail verification."""
    inv = GroundedSecurityAnalysis(
        finding_id="AWS-1",
        summary="Confirmed breach: attack succeeded on bucket-001.",
        observed_facts=[],
        potential_impact="Data was exfiltrated.",
        evidence_citations=[
            EvidenceCitation(
                chunk_id="FAKE-CHUNK",
                document_id="DOC-X",
                document_title="Fake",
            )
        ],
        recommendations=[],
        limitations=[],
        approval_required=True,
    )
    out = verification_agent(
        {"findings": [_finding()], "investigations": [inv], "retrieved_evidence": [_evidence()]}
    )
    assert out["verification_passed"] is False
    assert len(out["verification_issues"]) >= 2
