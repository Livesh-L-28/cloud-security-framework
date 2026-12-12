"""Deterministic validation of LLM security recommendations."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.response_schema import FindingInput


class RecommendationCategory(str, Enum):
    """Security control lifecycle categories."""

    DETECTION = "DETECTION"
    CONTAINMENT = "CONTAINMENT"
    REMEDIATION = "REMEDIATION"
    PREVENTION = "PREVENTION"


class RecommendationCheck(BaseModel):
    """Validation result for a single recommendation string."""

    model_config = ConfigDict(extra="forbid")

    recommendation: str = Field(..., min_length=1)
    category: RecommendationCategory
    is_valid: bool
    issues: list[str] = Field(default_factory=list)


class RecommendationValidationReport(BaseModel):
    """Aggregated recommendation validation report."""

    model_config = ConfigDict(extra="forbid")

    all_valid: bool
    checks: list[RecommendationCheck] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


def _categorize(text: str) -> RecommendationCategory:
    lower = text.lower()
    if any(k in lower for k in ("monitor", "alert", "cloudtrail", "access analyzer", "log", "detect")):
        return RecommendationCategory.DETECTION
    if any(k in lower for k in ("isolate", "revoke", "quarantine", "block", "disable public")):
        return RecommendationCategory.CONTAINMENT
    if any(k in lower for k in ("prevent", "enforce", "least privilege", "guardrail", "scp")):
        return RecommendationCategory.PREVENTION
    return RecommendationCategory.REMEDIATION


def validate_recommendations(
    recommendations: list[str],
    finding: FindingInput | None = None,
) -> RecommendationValidationReport:
    """Validate recommendations against domain safety and technical correctness rules."""
    checks: list[RecommendationCheck] = []
    all_issues: list[str] = []

    finding_type = finding.finding_type.upper() if finding else ""
    evidence = (finding.evidence or {}) if finding else {}
    exploited = evidence.get("exploited") is True or evidence.get("breach_confirmed") is True

    for rec in recommendations:
        text = rec.strip()
        if not text:
            continue
        lower = text.lower()
        rec_issues: list[str] = []

        # Rule 1: Do not recommend SSE-C as a public access control solution
        if ("sse-c" in lower or "server-side encryption" in lower) and (
            "PUBLIC" in finding_type or "public access" in lower or "unauthorized download" in lower
        ):
            rec_issues.append(
                "Encryption (e.g., SSE-C) does not restrict public bucket access; use Block Public Access or bucket policies."
            )

        # Rule 2: Do not claim exploitation occurred without supporting logs
        if not exploited and any(
            phrase in lower for phrase in ("breach confirmed", "attacker exfiltrated", "was exploited")
        ):
            rec_issues.append(
                "Recommendation assumes confirmed exploitation without supporting access logs."
            )

        # Rule 3: Destructive changes require impact analysis
        if any(
            phrase in lower
            for phrase in ("delete bucket", "delete iam role", "drop database", "terminate instance")
        ) and "impact" not in lower:
            rec_issues.append(
                "Destructive resource deletion recommended without operational impact analysis."
            )

        is_valid = len(rec_issues) == 0
        all_issues.extend(rec_issues)
        checks.append(
            RecommendationCheck(
                recommendation=text,
                category=_categorize(text),
                is_valid=is_valid,
                issues=rec_issues,
            )
        )

    return RecommendationValidationReport(
        all_valid=len(all_issues) == 0,
        checks=checks,
        issues=all_issues,
    )
