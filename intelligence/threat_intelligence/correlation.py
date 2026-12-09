"""Evidence-based threat correlation engine for AWS and API findings."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.response_schema import FindingInput


class IncidentStatus(str, Enum):
    """Non-conclusive statuses for correlated findings."""

    POTENTIAL_RELATIONSHIP = "POTENTIAL_RELATIONSHIP"
    NEEDS_INVESTIGATION = "NEEDS_INVESTIGATION"


class CorrelatedIncident(BaseModel):
    """Pydantic model representing a potential relationship between findings."""

    model_config = ConfigDict(extra="forbid")

    incident_id: str = Field(..., min_length=1)
    related_finding_ids: list[str] = Field(..., min_length=2)
    relationship_types: list[str] = Field(..., min_length=1)
    correlation_reasons: list[str] = Field(..., min_length=1)
    supporting_evidence: dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(..., ge=0.0, le=1.0)
    incident_status: IncidentStatus
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


def _get_str(evidence: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        val = evidence.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def evaluate_pair(
    f1: FindingInput,
    f2: FindingInput,
    time_window_seconds: int = 3600,
) -> dict[str, Any] | None:
    """Evaluate evidence-based correlation rules between two findings.

    Time proximity alone is never sufficient for correlation.
    """
    ev1 = f1.evidence or {}
    ev2 = f2.evidence or {}

    rel_types: list[str] = []
    reasons: list[str] = []
    evidence_refs: dict[str, Any] = {}
    strong_match = False

    # 1. Explicit shared request_id or trace_id
    trace1 = _get_str(ev1, "trace_id", "request_id")
    trace2 = _get_str(ev2, "trace_id", "request_id")
    if trace1 and trace2 and trace1 == trace2:
        strong_match = True
        rel_types.append("SHARED_TRACE_OR_REQUEST_ID")
        reasons.append(f"Both findings share correlation identifier '{trace1}'.")
        evidence_refs["shared_trace_id"] = trace1

    # 2. Same resource_id
    if f1.resource_id == f2.resource_id:
        strong_match = True
        rel_types.append("SAME_RESOURCE")
        reasons.append(f"Both findings reference resource_id '{f1.resource_id}'.")
        evidence_refs["resource_id"] = f1.resource_id

    # 3. API endpoint mapped to AWS resource
    mapped_1_to_2 = _get_str(ev1, "backed_by_resource", "aws_resource_id", "target_resource_id")
    mapped_2_to_1 = _get_str(ev2, "backed_by_resource", "aws_resource_id", "target_resource_id")
    if mapped_1_to_2 == f2.resource_id or mapped_2_to_1 == f1.resource_id:
        strong_match = True
        target = mapped_1_to_2 if mapped_1_to_2 == f2.resource_id else mapped_2_to_1
        rel_types.append("API_TO_AWS_RESOURCE")
        reasons.append(f"API finding maps directly to AWS resource '{target}'.")
        evidence_refs["mapped_resource_id"] = target

    # 4. Shared identity / principal
    id1 = _get_str(ev1, "principal", "iam_principal", "client_id")
    id2 = _get_str(ev2, "principal", "iam_principal", "client_id")
    if id1 and id2 and id1 == id2:
        strong_match = True
        rel_types.append("SHARED_IDENTITY")
        reasons.append(f"Both findings involve principal/identity '{id1}'.")
        evidence_refs["shared_identity"] = id1

    # 5. Same AWS account (contextual)
    acc1 = _get_str(ev1, "account_id")
    acc2 = _get_str(ev2, "account_id")
    if acc1 and acc2 and acc1 == acc2:
        rel_types.append("SAME_AWS_ACCOUNT")
        reasons.append(f"Both findings belong to AWS account '{acc1}'.")
        evidence_refs["account_id"] = acc1

    if not rel_types:
        return None

    delta_seconds = abs((f1.timestamp - f2.timestamp).total_seconds())
    within_window = delta_seconds <= time_window_seconds
    evidence_refs["time_delta_seconds"] = delta_seconds
    evidence_refs["within_time_window"] = within_window

    # Contextual account match alone outside time window is too weak
    if not strong_match and not within_window:
        return None

    confidence = 0.85 if (strong_match and within_window) else (0.75 if strong_match else 0.45)
    status = (
        IncidentStatus.NEEDS_INVESTIGATION
        if strong_match
        else IncidentStatus.POTENTIAL_RELATIONSHIP
    )

    return {
        "relationship_types": rel_types,
        "correlation_reasons": reasons,
        "supporting_evidence": evidence_refs,
        "confidence": confidence,
        "incident_status": status,
    }


def correlate_findings(
    findings: list[FindingInput],
    time_window_seconds: int = 3600,
) -> list[CorrelatedIncident]:
    """Identify evidence-backed relationships across a list of findings."""
    if time_window_seconds < 0:
        raise ValueError("time_window_seconds must be >= 0")

    incidents: list[CorrelatedIncident] = []
    for i in range(len(findings)):
        for j in range(i + 1, len(findings)):
            f1, f2 = findings[i], findings[j]
            match = evaluate_pair(f1, f2, time_window_seconds=time_window_seconds)
            if match is None:
                continue

            pair_ids = sorted([f1.finding_id, f2.finding_id])
            digest = hashlib.sha256(":".join(pair_ids).encode()).hexdigest()[:8].upper()
            incidents.append(
                CorrelatedIncident(
                    incident_id=f"INC-{digest}",
                    related_finding_ids=pair_ids,
                    relationship_types=match["relationship_types"],
                    correlation_reasons=match["correlation_reasons"],
                    supporting_evidence=match["supporting_evidence"],
                    confidence=match["confidence"],
                    incident_status=match["incident_status"],
                )
            )

    return incidents
