"""SQLAlchemy 2.x ORM models for findings, incidents, analyses, governance, and audit."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base declarative class."""


class FindingORM(Base):
    """Persisted AWS or API security finding."""

    __tablename__ = "findings"
    __table_args__ = (
        Index("ix_findings_source_severity", "source", "severity"),
        Index("ix_findings_source_id", "source", "id"),
        Index("ix_findings_severity_id", "severity", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(16), index=True)
    resource_id: Mapped[str] = mapped_column(String(256), index=True)
    resource_type: Mapped[str] = mapped_column(String(64))
    finding_type: Mapped[str] = mapped_column(String(128))
    severity: Mapped[str] = mapped_column(String(32), index=True)
    description: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    principal: Mapped[str | None] = mapped_column(String(256), nullable=True)
    account_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    related_resource_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class IncidentORM(Base):
    """Persisted correlated incident."""

    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    related_finding_ids: Mapped[list[str]] = mapped_column(JSON)
    relationship_types: Mapped[list[str]] = mapped_column(JSON)
    correlation_reasons: Mapped[list[str]] = mapped_column(JSON)
    supporting_evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence: Mapped[float] = mapped_column(Float)
    incident_status: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SecurityAnalysisORM(Base):
    """Persisted grounded security analysis for a finding."""

    __tablename__ = "security_analyses"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("findings.finding_id"), index=True
    )
    summary: Mapped[str] = mapped_column(Text)
    observed_facts: Mapped[list[str]] = mapped_column(JSON, default=list)
    potential_impact: Mapped[str] = mapped_column(Text)
    evidence_citations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list)
    limitations: Mapped[list[str]] = mapped_column(JSON, default=list)
    investigation_status: Mapped[str] = mapped_column(
        String(32), default="COMPLETED_UNVERIFIED", server_default="COMPLETED_UNVERIFIED"
    )
    verification_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_issues: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class GovernanceDecisionORM(Base):
    """Persisted deterministic governance decision."""

    __tablename__ = "governance_decisions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("findings.finding_id"), index=True
    )
    risk_level: Mapped[str] = mapped_column(String(32))
    action_recommended: Mapped[str] = mapped_column(String(64))
    approval_required: Mapped[bool] = mapped_column(Boolean)
    policy_reason: Mapped[str] = mapped_column(Text)
    execution_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ApprovalRecordORM(Base):
    """Persisted human approval request and review state."""

    __tablename__ = "approval_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    approval_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    target_id: Mapped[str] = mapped_column(String(128), index=True)
    requested_action: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[str] = mapped_column(String(128))
    approval_status: Mapped[str] = mapped_column(String(32), index=True)
    reviewer_identity: Mapped[str | None] = mapped_column(String(128), nullable=True)
    review_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewer_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    policy_decision: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AuditEventORM(Base):
    """Append-only hash-chained audit event."""

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    target_id: Mapped[str] = mapped_column(String(128), index=True)
    actor: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(128))
    previous_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    new_status: Mapped[str] = mapped_column(String(64))
    evidence_references: Mapped[list[str]] = mapped_column(JSON, default=list)
    governance_decision: Mapped[str] = mapped_column(String(64))
    approval_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    previous_hash: Mapped[str] = mapped_column(String(64))
    event_hash: Mapped[str] = mapped_column(String(64))


class AuditChainHeadORM(Base):
    """Singleton serialization point for the global audit chain."""

    __tablename__ = "audit_chain_head"
    __table_args__ = (CheckConstraint("id = 1", name="ck_audit_chain_singleton"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    event_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)


class UserORM(Base):
    """Application user account with bcrypt password hash and RBAC role."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(32), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
