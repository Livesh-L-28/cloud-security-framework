"""Backend service layer integrating DB persistence with Days 1-7 intelligence."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from database.audit_chain import event_digest, lock_head
from database.models import (
    ApprovalRecordORM,
    AuditEventORM,
    FindingORM,
    GovernanceDecisionORM,
    IncidentORM,
    SecurityAnalysisORM,
)
from intelligence.agents.graph import run_security_workflow
from intelligence.agents.state import InvestigationStatus
from intelligence.governance.approval import ApprovalStatus
from intelligence.governance.policy_engine import PolicyDecisionType
from intelligence.llm.ollama_client import OllamaClient
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever
from intelligence.threat_intelligence.risk_scoring import RiskLevel, score_finding


def _record_audit_event(
    db: Session,
    target_id: str,
    actor: str,
    action: str,
    new_status: str,
    governance_decision: str,
    previous_status: str | None = None,
    evidence_references: list[str] | None = None,
    approval_reference: str | None = None,
) -> AuditEventORM:
    """Append a SHA-256 hash-chained audit event to the database."""
    head = lock_head(db)
    prev_hash = head.event_hash
    event_id = f"AUD-{uuid.uuid4().hex[:10].upper()}"
    ts = datetime.now(UTC)
    refs = list(evidence_references or [])

    payload = {
        "event_id": event_id,
        "timestamp": ts.isoformat(),
        "target_id": target_id,
        "actor": actor,
        "action": action,
        "previous_status": previous_status,
        "new_status": new_status,
        "evidence_references": refs,
        "governance_decision": governance_decision,
        "approval_reference": approval_reference,
        "previous_hash": prev_hash,
    }
    event_hash = event_digest(payload)

    row = AuditEventORM(
        event_id=event_id,
        timestamp=ts,
        target_id=target_id,
        actor=actor,
        action=action,
        previous_status=previous_status,
        new_status=new_status,
        evidence_references=refs,
        governance_decision=governance_decision,
        approval_reference=approval_reference,
        previous_hash=prev_hash,
        event_hash=event_hash,
    )
    db.add(row)
    head.event_hash = event_hash
    db.flush()
    return row


def _enrich_evidence(finding: FindingInput) -> dict[str, Any]:
    ev = dict(finding.evidence or {})
    if finding.principal and "principal" not in ev:
        ev["principal"] = finding.principal
    if finding.account_id and "account_id" not in ev:
        ev["account_id"] = finding.account_id
    if finding.related_resource_id and "backed_by_resource" not in ev:
        ev["backed_by_resource"] = finding.related_resource_id
    return ev


def create_finding(
    db: Session,
    finding: FindingInput,
    actor: str = "api_ingestion",
) -> FindingORM:
    """Persist a validated finding and compute its initial deterministic risk score."""
    existing = db.execute(
        select(FindingORM).where(FindingORM.finding_id == finding.finding_id)
    ).scalar_one_or_none()
    if existing is not None:
        raise ValueError(f"Duplicate finding_id: '{finding.finding_id}' already exists.")

    enriched_ev = _enrich_evidence(finding)
    enriched_finding = finding.model_copy(update={"evidence": enriched_ev})
    risk = score_finding(enriched_finding)

    row = FindingORM(
        finding_id=finding.finding_id,
        source=finding.source.value,
        resource_id=finding.resource_id,
        resource_type=finding.resource_type,
        finding_type=finding.finding_type,
        severity=finding.severity.value,
        description=finding.description,
        confidence=finding.confidence,
        timestamp=finding.timestamp,
        evidence=enriched_ev,
        principal=finding.principal,
        account_id=finding.account_id,
        related_resource_id=finding.related_resource_id,
        is_synthetic=finding.is_synthetic,
        risk_score=risk.risk_score,
        risk_level=risk.risk_level.value,
    )
    db.add(row)
    _record_audit_event(
        db=db,
        target_id=finding.finding_id,
        actor=actor,
        action="FINDING_INGESTED",
        new_status="INGESTED",
        governance_decision="PENDING_ANALYSIS",
    )
    db.commit()
    db.refresh(row)
    return row


def _orm_to_finding_input(row: FindingORM) -> FindingInput:
    return FindingInput(
        finding_id=row.finding_id,
        source=row.source,
        resource_id=row.resource_id,
        resource_type=row.resource_type,
        finding_type=row.finding_type,
        severity=row.severity,
        description=row.description,
        confidence=row.confidence,
        timestamp=row.timestamp,
        evidence=row.evidence or {},
        principal=row.principal,
        account_id=row.account_id,
        related_resource_id=row.related_resource_id,
        is_synthetic=row.is_synthetic,
    )


def run_analysis_pipeline(
    db: Session,
    finding_ids: list[str] | None = None,
    requested_by: str = "governance_agent",
    retriever: HybridRetriever | None = None,
    reranker: CrossEncoderReranker | None = None,
    llm_client: OllamaClient | None = None,
) -> dict[str, Any]:
    """Run the Day 6+7 LangGraph intelligence pipeline on stored findings and persist results."""
    stmt = select(FindingORM)
    if finding_ids:
        stmt = stmt.where(FindingORM.finding_id.in_(finding_ids))
    rows = list(db.execute(stmt).scalars().all())
    if not rows:
        raise ValueError("No matching findings found to analyze.")

    inputs = [_orm_to_finding_input(r) for r in rows]
    wf = run_security_workflow(
        inputs,
        retriever=retriever,
        reranker=reranker,
        llm_client=llm_client,
    )

    lock_head(db)
    verification_passed = bool(wf.get("verification_passed", False))
    verification_issues = list(wf.get("verification_issues", []))
    statuses = wf["investigation_statuses"]
    per_finding_issues = wf["verification_issues_by_finding"]

    for inv in wf.get("investigations", []):
        db.add(
            SecurityAnalysisORM(
                finding_id=inv.finding_id,
                summary=inv.summary,
                observed_facts=inv.observed_facts,
                potential_impact=inv.potential_impact,
                evidence_citations=[c.model_dump(mode="json") for c in inv.evidence_citations],
                recommendations=inv.recommendations,
                limitations=inv.limitations,
                investigation_status=statuses[inv.finding_id].value,
                verification_passed=statuses[inv.finding_id] == InvestigationStatus.VERIFIED,
                verification_issues=per_finding_issues.get(inv.finding_id, []),
            )
        )

    for inc in wf.get("correlated_incidents", []):
        existing_inc = db.execute(
            select(IncidentORM).where(IncidentORM.incident_id == inc.incident_id)
        ).scalar_one_or_none()
        if existing_inc is None:
            db.add(
                IncidentORM(
                    incident_id=inc.incident_id,
                    related_finding_ids=inc.related_finding_ids,
                    relationship_types=inc.relationship_types,
                    correlation_reasons=inc.correlation_reasons,
                    supporting_evidence=inc.supporting_evidence,
                    confidence=inc.confidence,
                    incident_status=inc.incident_status.value,
                    created_at=inc.created_at,
                )
            )

    for dec in wf.get("governance_decisions", []):
        db.add(
            GovernanceDecisionORM(
                finding_id=dec.finding_id,
                risk_level=dec.risk_level.value,
                action_recommended=dec.action_recommended.value,
                approval_required=dec.approval_required,
                policy_reason=dec.policy_reason,
                execution_allowed=dec.execution_allowed,
            )
        )
        if dec.approval_required:
            existing_apr = db.execute(
                select(ApprovalRecordORM).where(
                    ApprovalRecordORM.target_id == dec.finding_id,
                    ApprovalRecordORM.approval_status == ApprovalStatus.PENDING.value,
                )
            ).scalar_one_or_none()
            if existing_apr is None:
                now = datetime.now(UTC)
                db.add(
                    ApprovalRecordORM(
                        approval_id=f"APR-{uuid.uuid4().hex[:8].upper()}",
                        target_id=dec.finding_id,
                        requested_action=f"Review and authorize remediation for {dec.finding_id}",
                        requested_by=requested_by,
                        approval_status=ApprovalStatus.PENDING.value,
                        policy_decision=PolicyDecisionType.REQUIRE_HUMAN_APPROVAL.value,
                        created_at=now,
                        expires_at=now + timedelta(hours=24),
                    )
                )

        _record_audit_event(
            db=db,
            target_id=dec.finding_id,
            actor="langgraph_workflow",
            action="ANALYSIS_COMPLETED" if statuses[dec.finding_id] == InvestigationStatus.VERIFIED
            else "INVESTIGATION_UNVERIFIED",
            previous_status="INGESTED",
            new_status=dec.action_recommended.value,
            governance_decision=dec.action_recommended.value,
        )

    db.commit()
    return {
        "analyzed_findings": len(inputs),
        "correlated_incidents": len(wf.get("correlated_incidents", [])),
        "verification_passed": verification_passed,
        "verification_issues": verification_issues,
        "investigation_statuses": statuses,
        "node_errors": wf.get("node_errors", []),
    }


def process_approval_action(
    db: Session,
    approval_id: str,
    approved: bool,
    reviewer_identity: str,
    comments: str = "",
) -> ApprovalRecordORM:
    """Approve or reject a PENDING approval record and append an audit event."""
    lock_head(db)
    row = db.execute(
        select(ApprovalRecordORM).where(ApprovalRecordORM.approval_id == approval_id)
    ).scalar_one_or_none()
    if row is None:
        raise LookupError(f"Approval '{approval_id}' not found.")
    if row.requested_by == reviewer_identity.strip():
        raise PermissionError("Users cannot approve or reject their own requests.")
    if row.approval_status != ApprovalStatus.PENDING.value:
        raise ValueError(f"Approval '{approval_id}' is already {row.approval_status}.")

    expires_at = row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= datetime.now(UTC):
        raise ValueError("Approval request has expired.")
    if approved:
        latest_status = db.scalar(
            select(SecurityAnalysisORM.investigation_status)
            .where(SecurityAnalysisORM.finding_id == row.target_id)
            .order_by(SecurityAnalysisORM.id.desc()).limit(1)
        )
        if latest_status != InvestigationStatus.VERIFIED.value:
            raise PermissionError("A verified investigation is required for approval.")

    new_status = ApprovalStatus.APPROVED.value if approved else ApprovalStatus.REJECTED.value
    row.approval_status = new_status
    row.reviewer_identity = reviewer_identity.strip()
    row.review_timestamp = datetime.now(UTC)
    row.reviewer_comments = comments.strip() or None

    _record_audit_event(
        db=db,
        target_id=row.target_id,
        actor=row.reviewer_identity,
        action="APPROVAL_REVIEWED",
        previous_status=ApprovalStatus.PENDING.value,
        new_status=new_status,
        governance_decision="ALLOW" if approved else "BLOCK",
        approval_reference=row.approval_id,
    )
    db.commit()
    db.refresh(row)
    return row


def get_risk_summary(db: Session) -> dict[str, Any]:
    """Compute risk distribution summary from stored findings."""
    rows = db.execute(
        select(
            FindingORM.risk_level,
            func.count(FindingORM.id),
            func.count(case((FindingORM.source == "AWS", 1))),
            func.count(case((FindingORM.source == "API", 1))),
            func.count(case((FindingORM.is_synthetic.is_(True), 1))),
        ).group_by(FindingORM.risk_level)
    ).all()
    counts = {row[0]: row[1] for row in rows}
    return {
        "total_findings": sum(row[1] for row in rows),
        "aws_findings": sum(row[2] for row in rows),
        "api_findings": sum(row[3] for row in rows),
        "synthetic_findings": sum(row[4] for row in rows),
        "risk_distribution": {level.value: counts.get(level.value, 0) for level in RiskLevel},
    }
