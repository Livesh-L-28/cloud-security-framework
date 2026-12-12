"""Day 7 demonstration: Claim Verification, Policy Engine, Approval, Simulation & Audit.

NOTE: Uses synthetic demonstration data only; no live AWS APIs are called.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from intelligence.governance import (
    AuditTrail,
    PolicyDecisionType,
    build_remediation_plan,
    create_approval_request,
    evaluate_governance_policy,
    review_approval,
    simulate_remediation,
)
from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import RerankedResultItem
from intelligence.threat_intelligence.risk_scoring import score_finding
from intelligence.verification import validate_recommendations, verify_analysis_claims


def main() -> None:
    """Demonstrate end-to-end Day 7 verification, governance, approval, simulation, and audit."""
    finding = FindingInput(
        finding_id="SYNTH-AWS-001",
        source="AWS",
        resource_id="prod-customer-bucket",
        resource_type="S3",
        finding_type="PUBLIC_BUCKET",
        severity="CRITICAL",
        description="Synthetic test: Public access is enabled on prod-customer-bucket.",
        confidence=0.95,
        timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
        evidence={"public_access": True},
    )

    evidence = [
        RerankedResultItem(
            chunk_id="AWS-S3-BLOCK-PUB-E1085B-0006",
            document_id="AWS-S3-BLOCK-PUB-E1085B",
            content="Configure S3 Block Public Access settings to prevent public access to buckets.",
            source_category=SourceCategory.AWS,
            document_title="Blocking public access to your Amazon S3 storage",
            source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html",
            rrf_score=0.031,
            rerank_score=6.2,
        )
    ]

    analysis = GroundedSecurityAnalysis(
        finding_id="SYNTH-AWS-001",
        summary="Configure S3 Block Public Access to prevent public access on prod-customer-bucket.",
        observed_facts=["Public access is enabled on prod-customer-bucket."],
        potential_impact="Unauthorized public read access to stored objects.",
        evidence_citations=[
            EvidenceCitation(
                chunk_id="AWS-S3-BLOCK-PUB-E1085B-0006",
                document_id="AWS-S3-BLOCK-PUB-E1085B",
                document_title="Blocking public access to your Amazon S3 storage",
                source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html",
            )
        ],
        recommendations=["Enable S3 Block Public Access on prod-customer-bucket."],
        limitations=[],
        approval_required=True,
    )

    claim_report = verify_analysis_claims(analysis, evidence, finding=finding)
    rec_report = validate_recommendations(analysis.recommendations, finding=finding)
    risk = score_finding(finding)
    policy = evaluate_governance_policy(
        finding_id=finding.finding_id,
        risk_score=risk.risk_score,
        risk_level=risk.risk_level,
        confidence=finding.confidence,
        verification_passed=claim_report.overall_passed and rec_report.all_valid,
        resource_criticality="CRITICAL",
    )

    plan = build_remediation_plan(finding, analysis.recommendations[0], required_approval=True)
    req = create_approval_request(
        finding.finding_id,
        plan.recommended_action,
        "governance_agent",
        PolicyDecisionType.REQUIRE_HUMAN_APPROVAL,
    )
    blocked_sim = simulate_remediation(plan, approval=req)
    approved = review_approval(
        req, approved=True, reviewer_identity="sec-lead@example.com", comments="Approved for dry-run."
    )
    allowed_sim = simulate_remediation(plan, approval=approved)

    trail = AuditTrail()
    trail.record(
        target_id=finding.finding_id,
        actor="governance_agent",
        action="POLICY_EVALUATED",
        new_status=policy.decision.value,
        governance_decision=policy.decision.value,
        evidence_references=[c.chunk_id for c in analysis.evidence_citations],
    )
    trail.record(
        target_id=finding.finding_id,
        actor=approved.reviewer_identity or "reviewer",
        action="SIMULATE_REMEDIATION",
        previous_status="PENDING",
        new_status="SIMULATED",
        governance_decision="ALLOW",
        evidence_references=[c.chunk_id for c in analysis.evidence_citations],
        approval_reference=approved.approval_id,
    )

    print("=== CLAIM VERIFICATION ===")
    print(claim_report.model_dump_json(indent=2))
    print("\n=== GOVERNANCE POLICY ===")
    print(policy.model_dump_json(indent=2))
    print("\n=== SIMULATION (BEFORE APPROVAL vs AFTER APPROVAL) ===")
    print(json.dumps({"before": blocked_sim.model_dump(), "after": allowed_sim.model_dump()}, indent=2))
    print(f"\n=== AUDIT TRAIL INTEGRITY ===\n  events={len(trail.events)} | valid={trail.verify_integrity()}")


if __name__ == "__main__":
    main()
