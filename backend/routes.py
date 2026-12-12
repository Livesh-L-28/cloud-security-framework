"""FastAPI route definitions with JWT authentication and RBAC."""

from __future__ import annotations

import os
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.auth import (
    AuthenticatedUser,
    UserRole,
    create_access_token,
    get_current_user,
    hash_password,
    login_rate_limiter,
    require_roles,
    verify_password,
)
from backend.schemas import (
    AnalyzeRequest,
    ApprovalActionRequest,
    FindingDetailResponse,
    FindingListItem,
    FindingPage,
    FindingResponse,
    LoginRequest,
    RiskSummaryResponse,
    TokenResponse,
    UserCreateRequest,
)
from backend.service import (
    create_finding,
    get_risk_summary,
    process_approval_action,
    run_analysis_pipeline,
)
from database.models import (
    ApprovalRecordORM,
    AuditEventORM,
    FindingORM,
    GovernanceDecisionORM,
    IncidentORM,
    SecurityAnalysisORM,
    UserORM,
)
from database.session import get_db
from intelligence.llm.response_schema import FindingInput, FindingSource, SeverityLevel

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]

AnyAuthenticated = Annotated[AuthenticatedUser, Depends(get_current_user)]
AnalystOrAdmin = Annotated[
    AuthenticatedUser, Depends(require_roles(UserRole.ADMIN, UserRole.ANALYST))
]
ApproverOrAdmin = Annotated[
    AuthenticatedUser, Depends(require_roles(UserRole.ADMIN, UserRole.APPROVER))
]
AdminOnly = Annotated[AuthenticatedUser, Depends(require_roles(UserRole.ADMIN))]


@router.get("/health")
def health_check() -> dict[str, str]:
    """Public health check endpoint for container and load-balancer probes."""
    return {"status": "ok"}


@router.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: DbSession) -> TokenResponse:
    """Authenticate user credentials and issue a signed JWT."""
    login_rate_limiter.check(request)
    user = db.execute(
        select(UserORM).where(UserORM.username == payload.username.strip())
    ).scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    role = UserRole(user.role)
    token = create_access_token(username=user.username, role=role)
    return TokenResponse(access_token=token, username=user.username, role=role)


@router.get("/api/auth/me")
def get_me(current_user: AnyAuthenticated) -> dict[str, str]:
    """Return the currently authenticated user's identity and role."""
    return {"username": current_user.username, "role": current_user.role.value}


@router.post("/api/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    db: DbSession,
    _admin: AdminOnly,
) -> dict[str, str]:
    """Create a new user account (ADMIN only)."""
    existing = db.execute(
        select(UserORM).where(UserORM.username == payload.username.strip())
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{payload.username}' already exists.",
        )
    user = UserORM(
        username=payload.username.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role.value,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return {"username": user.username, "role": user.role}


@router.post("/api/findings", response_model=FindingResponse, status_code=status.HTTP_201_CREATED)
def ingest_finding(
    finding: FindingInput,
    db: DbSession,
    current_user: AnalystOrAdmin,
) -> FindingORM:
    """Ingest and validate a normalized AWS or API security finding (ADMIN/ANALYST)."""
    try:
        return create_finding(db, finding, actor=current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/api/findings", response_model=list[FindingResponse])
def list_findings(
    db: DbSession, _user: AnyAuthenticated,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[FindingORM]:
    """Return a bounded page with the existing list response shape."""
    return list(db.scalars(select(FindingORM).order_by(FindingORM.id.desc()).limit(limit).offset(offset)))


@router.get("/api/findings/page", response_model=FindingPage)
def page_findings(
    db: DbSession, _user: AnyAuthenticated,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    source: FindingSource | None = None,
    severity: SeverityLevel | None = None,
    search: Annotated[str, Query(max_length=256)] = "",
    sort: Literal["newest", "risk_asc", "risk_desc"] = "newest",
    include_total: bool = True,
) -> dict[str, Any]:
    predicates = []
    if source is not None:
        predicates.append(FindingORM.source == source.value)
    if severity is not None:
        predicates.append(FindingORM.severity == severity.value)
    if search.strip():
        predicates.append(or_(*(column.icontains(search.strip(), autoescape=True) for column in (
            FindingORM.finding_id, FindingORM.resource_id, FindingORM.finding_type
        ))))
    projection = select(*(getattr(FindingORM, field) for field in FindingListItem.model_fields))
    order = {
        "newest": (),
        "risk_asc": (FindingORM.risk_score.asc().nulls_last(),),
        "risk_desc": (FindingORM.risk_score.desc().nulls_last(),),
    }
    rows = db.execute(projection.where(*predicates).order_by(*order[sort], FindingORM.id.desc())
                      .limit(limit).offset(offset)).mappings().all()
    total = db.scalar(select(func.count()).select_from(FindingORM).where(*predicates)) if include_total else 0
    return {"items": rows, "total": total}


@router.get("/api/findings/{finding_id}", response_model=FindingDetailResponse)
def get_finding_detail(
    finding_id: str,
    db: DbSession,
    _user: AnyAuthenticated,
) -> dict[str, Any]:
    """Return finding details along with latest analysis and governance decision."""
    finding = db.execute(
        select(FindingORM).where(FindingORM.finding_id == finding_id)
    ).scalar_one_or_none()
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")

    analysis = (
        db.execute(
            select(SecurityAnalysisORM)
            .where(SecurityAnalysisORM.finding_id == finding_id)
            .order_by(SecurityAnalysisORM.id.desc())
        )
        .scalars()
        .first()
    )
    governance = (
        db.execute(
            select(GovernanceDecisionORM)
            .where(GovernanceDecisionORM.finding_id == finding_id)
            .order_by(GovernanceDecisionORM.id.desc())
        )
        .scalars()
        .first()
    )

    return {
        "finding": finding,
        "analysis": (
            {
                "summary": analysis.summary,
                "observed_facts": analysis.observed_facts,
                "potential_impact": analysis.potential_impact,
                "evidence_citations": analysis.evidence_citations,
                "recommendations": analysis.recommendations,
                "limitations": analysis.limitations,
                "investigation_status": analysis.investigation_status,
                "verification_passed": analysis.investigation_status == "VERIFIED" and analysis.verification_passed,
                "verification_issues": analysis.verification_issues,
            }
            if analysis
            else None
        ),
        "governance": (
            {
                "risk_level": governance.risk_level,
                "action_recommended": governance.action_recommended,
                "approval_required": governance.approval_required,
                "policy_reason": governance.policy_reason,
                "execution_allowed": governance.execution_allowed,
            }
            if governance
            else None
        ),
    }


@router.post("/api/analyze")
def analyze_findings_endpoint(
    request: Request,
    db: DbSession,
    current_user: AnalystOrAdmin,
    payload: AnalyzeRequest | None = None,
) -> dict[str, Any]:
    """Trigger the LangGraph intelligence & governance pipeline (ADMIN/ANALYST)."""
    if os.getenv("AEGIS_ENFORCE_READINESS") == "1" and not request.app.state.retrieval_started:
        raise HTTPException(status_code=503, detail="Retrieval startup validation failed.")
    ids = payload.finding_ids if payload else []
    try:
        return run_analysis_pipeline(
            db,
            finding_ids=ids or None,
            requested_by=current_user.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/api/incidents")
def list_incidents(db: DbSession, _user: AnyAuthenticated) -> list[dict[str, Any]]:
    """List correlated incidents."""
    rows = list(db.execute(select(IncidentORM).order_by(IncidentORM.id.desc())).scalars().all())
    return [
        {
            "incident_id": r.incident_id,
            "related_finding_ids": r.related_finding_ids,
            "relationship_types": r.relationship_types,
            "correlation_reasons": r.correlation_reasons,
            "supporting_evidence": r.supporting_evidence,
            "confidence": r.confidence,
            "incident_status": r.incident_status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/api/risk-summary", response_model=RiskSummaryResponse)
def risk_summary(db: DbSession, _user: AnyAuthenticated) -> dict[str, Any]:
    """Return aggregated risk distribution across stored findings."""
    return get_risk_summary(db)


@router.get("/api/governance/approvals")
def list_approvals(db: DbSession, _user: AnyAuthenticated) -> list[dict[str, Any]]:
    """List all human approval records."""
    rows = list(
        db.execute(select(ApprovalRecordORM).order_by(ApprovalRecordORM.id.desc())).scalars().all()
    )
    return [
        {
            "approval_id": r.approval_id,
            "target_id": r.target_id,
            "requested_action": r.requested_action,
            "requested_by": r.requested_by,
            "approval_status": r.approval_status,
            "reviewer_identity": r.reviewer_identity,
            "review_timestamp": r.review_timestamp,
            "reviewer_comments": r.reviewer_comments,
            "policy_decision": r.policy_decision,
            "created_at": r.created_at,
            "expires_at": r.expires_at,
        }
        for r in rows
    ]


@router.post("/api/governance/approvals/{approval_id}")
def review_approval_endpoint(
    approval_id: str,
    payload: ApprovalActionRequest,
    db: DbSession,
    current_user: ApproverOrAdmin,
) -> dict[str, Any]:
    """Approve or reject a pending governance approval request (ADMIN/APPROVER)."""
    try:
        r = process_approval_action(
            db=db,
            approval_id=approval_id,
            approved=payload.approved,
            reviewer_identity=current_user.username,
            comments=payload.comments,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return {
        "approval_id": r.approval_id,
        "target_id": r.target_id,
        "approval_status": r.approval_status,
        "reviewer_identity": r.reviewer_identity,
        "review_timestamp": r.review_timestamp,
        "reviewer_comments": r.reviewer_comments,
    }


@router.get("/api/audit")
def list_audit_events(db: DbSession, _user: AnyAuthenticated) -> list[dict[str, Any]]:
    """Return append-only hash-chained audit events."""
    rows = list(db.execute(select(AuditEventORM).order_by(AuditEventORM.id.desc())).scalars().all())
    return [
        {
            "event_id": r.event_id,
            "timestamp": r.timestamp,
            "target_id": r.target_id,
            "actor": r.actor,
            "action": r.action,
            "previous_status": r.previous_status,
            "new_status": r.new_status,
            "evidence_references": r.evidence_references,
            "governance_decision": r.governance_decision,
            "approval_reference": r.approval_reference,
            "previous_hash": r.previous_hash,
            "event_hash": r.event_hash,
        }
        for r in rows
    ]
