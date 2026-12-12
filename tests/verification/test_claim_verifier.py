"""Unit tests for claim_verifier.py."""

from __future__ import annotations

from datetime import UTC, datetime

from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import RerankedResultItem
from intelligence.verification.claim_verifier import ClaimStatus, verify_analysis_claims


def _finding(public_access: bool = True) -> FindingInput:
    return FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Public access is enabled on the storage bucket.",
        confidence=0.95,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": public_access},
    )


def _chunk(cid: str = "AWS-S3-0001", text: str = "Enable S3 Block Public Access.") -> RerankedResultItem:
    return RerankedResultItem(
        chunk_id=cid,
        document_id="DOC-1",
        content=text,
        source_category=SourceCategory.AWS,
        document_title="S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        rrf_score=0.03,
        rerank_score=5.0,
    )


def test_valid_evidence_backed_claims() -> None:
    """Exact evidence and structured observations should pass."""
    analysis = GroundedSecurityAnalysis(
        finding_id="AWS-1",
        summary="Enable S3 Block Public Access.",
        observed_facts=["Public access is enabled on bucket-001."],
        potential_impact="Unknown.",
        evidence_citations=[
            EvidenceCitation(
                chunk_id="AWS-S3-0001",
                document_id="DOC-1",
                document_title="S3 Security",
                source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
            )
        ],
        recommendations=["Enable S3 Block Public Access."],
        limitations=[],
        approval_required=True,
    )
    report = verify_analysis_claims(analysis, [_chunk()], finding=_finding())
    assert report.overall_passed is True
    assert all(c.status == ClaimStatus.SUPPORTED for c in report.claims)


def test_invalid_citation_fails_verification() -> None:
    """Non-existent cited chunk_id should fail verification."""
    analysis = GroundedSecurityAnalysis(
        finding_id="AWS-1",
        summary="S3 bucket is public.",
        observed_facts=[],
        potential_impact="Exposure.",
        evidence_citations=[
            EvidenceCitation(
                chunk_id="NON-EXISTENT",
                document_id="DOC-X",
                document_title="Fake",
            )
        ],
        recommendations=[],
        limitations=[],
        approval_required=True,
    )
    report = verify_analysis_claims(analysis, [_chunk()], finding=_finding())
    assert report.overall_passed is False
    assert any("does not exist" in issue for issue in report.issues)


def test_unsupported_claim_detected() -> None:
    """Claim unrelated to cited passage should be marked UNSUPPORTED."""
    analysis = GroundedSecurityAnalysis(
        finding_id="AWS-1",
        summary="Kubernetes etcd cluster lacks TLS encryption.",
        observed_facts=[],
        potential_impact="Cluster compromise.",
        evidence_citations=[
            EvidenceCitation(
                chunk_id="AWS-S3-0001",
                document_id="DOC-1",
                document_title="S3 Security",
                source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
            )
        ],
        recommendations=[],
        limitations=[],
        approval_required=True,
    )
    report = verify_analysis_claims(analysis, [_chunk()], finding=_finding())
    assert report.overall_passed is False
    assert report.claims[0].status == ClaimStatus.IRRELEVANT_CITATION


def test_contradictory_evidence_detected() -> None:
    """Claim asserting public access when evidence has public_access=False is CONTRADICTED."""
    analysis = GroundedSecurityAnalysis(
        finding_id="AWS-1",
        summary="Public access is enabled on the bucket.",
        observed_facts=[],
        potential_impact="Exposure.",
        evidence_citations=[],
        recommendations=[],
        limitations=[],
        approval_required=True,
    )
    report = verify_analysis_claims(analysis, [], finding=_finding(public_access=False))
    assert report.overall_passed is False
    assert report.claims[0].status == ClaimStatus.CONTRADICTED


def test_insufficient_evidence_detected() -> None:
    """Query with no citations and no finding should yield INSUFFICIENT_EVIDENCE."""
    analysis = GroundedSecurityAnalysis(
        finding_id=None,
        summary="Exact download count cannot be determined.",
        observed_facts=[],
        potential_impact="Unknown.",
        evidence_citations=[],
        recommendations=[],
        limitations=["No access logs provided."],
        approval_required=False,
    )
    report = verify_analysis_claims(analysis, [], finding=None)
    assert report.claims[0].status == ClaimStatus.INSUFFICIENT_EVIDENCE


def test_literal_s3_guidance_cannot_clear_an_unrelated_database_finding() -> None:
    finding = _finding().model_copy(update={
        "resource_type": "RDS", "description": "Inventory included a database.",
        "evidence": {},
    })
    chunk = _chunk()
    analysis = GroundedSecurityAnalysis(
        finding_id=finding.finding_id, summary=finding.description, observed_facts=[finding.description],
        potential_impact="Unknown.", recommendations=[chunk.content], approval_required=False,
        evidence_citations=[EvidenceCitation.model_validate(
            chunk.model_dump(include=set(EvidenceCitation.model_fields))
        )],
    )
    result = verify_analysis_claims(analysis, [chunk], finding)
    assert result.overall_passed is False
    assert any("outside the finding's resource scope" in issue for issue in result.issues)
