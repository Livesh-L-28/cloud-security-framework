"""Append-only application audit trail with SHA-256 hash chaining.

Security note: Hash chaining detects post-hoc modification of stored events,
but does not independently prevent tampering by a privileged OS/storage actor.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field


class AuditEvent(BaseModel):
    """Single immutable audit record in the governance trail."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    target_id: str = Field(..., min_length=1)
    actor: str = Field(..., min_length=1)
    action: str = Field(..., min_length=1)
    previous_status: str | None = None
    new_status: str = Field(..., min_length=1)
    evidence_references: list[str] = Field(default_factory=list)
    governance_decision: str = Field(..., min_length=1)
    approval_reference: str | None = None
    previous_hash: str
    event_hash: str


def _compute_event_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AuditTrail:
    """In-memory append-only audit log with tamper-evident SHA-256 hash chaining."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    @property
    def events(self) -> list[AuditEvent]:
        """Return a shallow copy of recorded audit events."""
        return list(self._events)

    def record(
        self,
        target_id: str,
        actor: str,
        action: str,
        new_status: str,
        governance_decision: str,
        previous_status: str | None = None,
        evidence_references: list[str] | None = None,
        approval_reference: str | None = None,
    ) -> AuditEvent:
        """Append a new hash-chained AuditEvent."""
        prev_hash = self._events[-1].event_hash if self._events else ("0" * 64)
        event_id = f"AUD-{uuid.uuid4().hex[:10].upper()}"
        ts = datetime.now(UTC)
        refs = list(evidence_references or [])

        hash_input = {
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
        event_hash = _compute_event_hash(hash_input)

        event = AuditEvent(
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
        self._events.append(event)
        return event

    def verify_integrity(self) -> bool:
        """Verify that every event hash and chain link is intact."""
        expected_prev = "0" * 64
        for event in self._events:
            if event.previous_hash != expected_prev:
                return False
            hash_input = {
                "event_id": event.event_id,
                "timestamp": event.timestamp.isoformat(),
                "target_id": event.target_id,
                "actor": event.actor,
                "action": event.action,
                "previous_status": event.previous_status,
                "new_status": event.new_status,
                "evidence_references": event.evidence_references,
                "governance_decision": event.governance_decision,
                "approval_reference": event.approval_reference,
                "previous_hash": event.previous_hash,
            }
            if _compute_event_hash(hash_input) != event.event_hash:
                return False
            expected_prev = event.event_hash
        return True
