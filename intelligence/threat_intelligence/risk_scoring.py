"""Deterministic, explainable risk-scoring engine (prototype v1.0.0).

Formula:
    R = (0.4 * Severity) + (0.3 * Exposure) + (0.2 * Impact) + (0.1 * Confidence)
All factor inputs are normalized to [0.0, 100.0].
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.response_schema import FindingInput, SeverityLevel

SCORING_VERSION = "1.0.0-prototype"

SEVERITY_BASE_SCORES: dict[SeverityLevel, float] = {
    SeverityLevel.LOW: 25.0,
    SeverityLevel.MEDIUM: 50.0,
    SeverityLevel.HIGH: 75.0,
    SeverityLevel.CRITICAL: 95.0,
}


class RiskLevel(str, Enum):
    """Standardized risk classification bands."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RiskAssessment(BaseModel):
    """Validated deterministic risk assessment for a single finding."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str = Field(..., min_length=1)
    severity_score: float = Field(..., ge=0.0, le=100.0)
    exposure_score: float = Field(..., ge=0.0, le=100.0)
    impact_score: float = Field(..., ge=0.0, le=100.0)
    confidence_score: float = Field(..., ge=0.0, le=100.0)
    risk_score: float = Field(..., ge=0.0, le=100.0)
    risk_level: RiskLevel
    explanation: dict[str, str]
    scoring_version: str = SCORING_VERSION


def _validate_factor(name: str, value: float | None) -> float:
    if value is None:
        raise ValueError(f"{name} is required and cannot be None.")
    if not (0.0 <= float(value) <= 100.0):
        raise ValueError(f"{name} must be between 0.0 and 100.0, got {value}.")
    return float(value)


def classify_risk_level(risk_score: float) -> RiskLevel:
    """Map numerical risk score [0, 100] to RiskLevel."""
    if risk_score < 30.0:
        return RiskLevel.LOW
    if risk_score < 50.0:
        return RiskLevel.MEDIUM
    if risk_score < 75.0:
        return RiskLevel.HIGH
    return RiskLevel.CRITICAL


def calculate_risk_score(
    finding_id: str,
    severity_score: float | None,
    exposure_score: float | None,
    impact_score: float | None,
    confidence_score: float | None,
) -> RiskAssessment:
    """Calculate deterministic risk score using weighted factors."""
    if not finding_id or not finding_id.strip():
        raise ValueError("finding_id cannot be empty.")

    sev = _validate_factor("severity_score", severity_score)
    exp = _validate_factor("exposure_score", exposure_score)
    imp = _validate_factor("impact_score", impact_score)
    conf = _validate_factor("confidence_score", confidence_score)

    raw_score = (0.4 * sev) + (0.3 * exp) + (0.2 * imp) + (0.1 * conf)
    risk_score = round(min(max(raw_score, 0.0), 100.0), 2)
    risk_level = classify_risk_level(risk_score)

    explanation = {
        "severity": f"0.4 * {sev:.1f} = {0.4 * sev:.2f}",
        "exposure": f"0.3 * {exp:.1f} = {0.3 * exp:.2f}",
        "impact": f"0.2 * {imp:.1f} = {0.2 * imp:.2f}",
        "confidence": f"0.1 * {conf:.1f} = {0.1 * conf:.2f}",
        "total": f"Sum = {risk_score:.2f} -> {risk_level.value}",
    }

    return RiskAssessment(
        finding_id=finding_id.strip(),
        severity_score=sev,
        exposure_score=exp,
        impact_score=imp,
        confidence_score=conf,
        risk_score=risk_score,
        risk_level=risk_level,
        explanation=explanation,
    )


def score_finding(finding: FindingInput) -> RiskAssessment:
    """Derive normalized 0-100 factors from a FindingInput and compute RiskAssessment."""
    sev = SEVERITY_BASE_SCORES[finding.severity]
    conf = round(finding.confidence * 100.0, 2)

    ev = finding.evidence or {}
    if ev.get("public_access") is True or ev.get("internet_exposed") is True:
        exp = 90.0
    elif ev.get("exposure_score") is not None:
        exp = float(ev["exposure_score"])
    else:
        exp = 50.0

    if ev.get("impact_score") is not None:
        imp = float(ev["impact_score"])
    elif finding.severity in (SeverityLevel.CRITICAL, SeverityLevel.HIGH):
        imp = 80.0
    else:
        imp = 45.0

    return calculate_risk_score(
        finding_id=finding.finding_id,
        severity_score=sev,
        exposure_score=exp,
        impact_score=imp,
        confidence_score=conf,
    )
