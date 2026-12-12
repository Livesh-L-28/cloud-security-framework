"""Unit tests for audit.py and Day 6 + Day 7 end-to-end integration."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

from intelligence.agents.graph import run_security_workflow
from intelligence.agents.state import GovernanceAction
from intelligence.governance.approval import create_approval_request, review_approval
from intelligence.governance.audit import AuditTrail
from intelligence.governance.policy_engine import PolicyDecisionType
from intelligence.governance.remediation import (
    build_remediation_plan,
    simulate_remediation,
)
from intelligence.llm.ollama_client import OllamaClient
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import (
    RerankedResultItem,
    RerankedRetrievalResponse,
)


def test_audit_trail_integrity_and_tamper_detection() -> None:
    """AuditTrail should hash-chain events and detect tampering."""
    trail = AuditTrail()
    trail.record(
        target_id="AWS-1",
        actor="governance_agent",
        action="POLICY_EVALUATED",
        new_status="REQUIRE_HUMAN_APPROVAL",
        governance_decision="REQUIRE_HUMAN_APPROVAL",
        evidence_references=["AWS-S3-0001"],
    )
    trail.record(
        target_id="AWS-1",
        actor="sec-lead@corp.local",
        action="APPROVAL_GRANTED",
        previous_status="PENDING",
        new_status="APPROVED",
        governance_decision="ALLOW",
        approval_reference="APR-1234",
    )
    assert trail.verify_integrity() is True

    # Simulate tampering with an existing event
    trail._events[0] = trail._events[0].model_copy(update={"new_status": "ALLOW"})
    assert trail.verify_integrity() is False


def test_day6_plus_day7_end_to_end_integration() -> None:
    """End-to-end Day 6 LangGraph + Day 7 verification, approval, simulation, and audit."""
    finding = FindingInput(
        finding_id="AWS-1",
        source="AWS",
        resource_id="bucket-001",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Public access is enabled on bucket-001.",
        confidence=0.95,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": True},
    )
    aws_item = RerankedResultItem(
        chunk_id="AWS-S3-0001",
        document_id="DOC-AWS",
        content="Enable S3 Block Public Access.",
        source_category=SourceCategory.AWS,
        document_title="S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        rrf_score=0.03,
        rerank_score=5.0,
    )
    fake_resp = RerankedRetrievalResponse(
        query="q", total_candidates=1, total_results=1, results=[aws_item]
    )

    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(
        {
            "finding_id": "AWS-1",
            "summary": "Enable S3 Block Public Access.",
            "observed_facts": ["Public access is enabled on bucket-001."],
            "potential_impact": "Unknown.",
            "evidence_citations": [
                {
                    "chunk_id": "AWS-S3-0001",
                    "document_id": "DOC-AWS",
                    "document_title": "S3 Security",
                    "source_url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
                }
            ],
            "recommendations": ["Enable S3 Block Public Access."],
            "limitations": [],
            "approval_required": True,
        }
    )

    with patch("intelligence.agents.cloud_agent.retrieve_and_rerank", return_value=fake_resp):
        wf = run_security_workflow([finding], llm_client=mock_client)

    assert wf["verification_passed"] is True
    assert wf["governance_decisions"][0].action_recommended == GovernanceAction.HUMAN_APPROVAL_REQUIRED

    plan = build_remediation_plan(finding, "Enable S3 Block Public Access", required_approval=True)
    req = create_approval_request(
        finding.finding_id,
        plan.recommended_action,
        "governance_agent",
        PolicyDecisionType.REQUIRE_HUMAN_APPROVAL,
    )
    approved = review_approval(req, approved=True, reviewer_identity="sec-lead@corp.local")
    sim = simulate_remediation(plan, approval=approved)
    assert sim.permitted is True
    assert sim.executed_live is False

    trail = AuditTrail()
    trail.record(
        target_id=finding.finding_id,
        actor="sec-lead@corp.local",
        action="SIMULATE_REMEDIATION",
        previous_status="PENDING",
        new_status="SIMULATED",
        governance_decision="ALLOW",
        evidence_references=["AWS-S3-0001"],
        approval_reference=approved.approval_id,
    )
    assert trail.verify_integrity() is True
