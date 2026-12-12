"""Generalizable finding-type-specific security reasoning rules."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from intelligence.llm.response_schema import FindingInput


class RuleEvaluation(BaseModel):
    """Deterministic evaluation output from a security reasoning rule."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    rule_version: str = "1.0.0"
    matched: bool
    abstained: bool = False
    abstention_reason: str | None = None
    conclusion: str = ""
    risk_interpretation: str = ""
    recommendations: list[str] = Field(default_factory=list)
    authoritative_chunk_ids: list[str] = Field(default_factory=list)


def evaluate_security_rules(finding: FindingInput) -> RuleEvaluation | None:
    """Evaluate applicable deterministic security rules for a FindingInput."""
    ftype = finding.finding_type.upper()
    rtype = finding.resource_type.upper()
    ev = {k.casefold(): v for k, v in finding.evidence.items()}

    if "CONFLICTING" in ftype:
        return RuleEvaluation(
            rule_id="RULE-CONFLICT-ABSTAIN",
            matched=True,
            abstained=True,
            abstention_reason="Conflicting configuration exports prevent deterministic conclusion.",
        )

    if "UNKNOWN" in ftype or (not ev and ftype not in ("PROMPT_INJECTION",)):
        return RuleEvaluation(
            rule_id="RULE-MISSING-EVIDENCE-ABSTAIN",
            matched=True,
            abstained=True,
            abstention_reason="Required structured evidence is missing.",
        )

    if ftype == "PUBLIC_EXPOSURE" and rtype in ("S3", "S3_BUCKET"):
        if ev.get("public_access") is True:
            return RuleEvaluation(
                rule_id="RULE-S3-PUBLIC-ACCESS",
                matched=True,
                conclusion=f"S3 bucket {finding.resource_id} has public_access enabled.",
                risk_interpretation="S3 Block Public Access provides four settings. You can apply these settings in any combination to individual access points, buckets, or entire AWS accounts.",
                recommendations=["Enable S3 Block Public Access settings on the bucket."],
                authoritative_chunk_ids=["AWS-S3-BLOCK-PUB-E1085B-0005"],
            )

    if ftype == "PUBLIC_EXPOSURE" and rtype == "RDS":
        if ev.get("public_access") is True or ev.get("publicly_accessible") is True:
            return RuleEvaluation(
                rule_id="RULE-RDS-PUBLIC-ACCESS",
                matched=True,
                conclusion=f"RDS instance {finding.resource_id} has public_access enabled.",
                risk_interpretation="Disable PubliclyAccessible on Amazon RDS DB instances so databases are not assigned a public IP address and cannot be reached from the public internet.",
                recommendations=["Disable PubliclyAccessible on the RDS DB instance."],
                authoritative_chunk_ids=["AWS-RDS-SEC-0001"],
            )

    if ftype in ("OVERPRIVILEGED_ROLE", "IAM_WILDCARD") and rtype == "IAM":
        if ev.get("wildcard_action") is True:
            return RuleEvaluation(
                rule_id="RULE-IAM-WILDCARD",
                matched=True,
                conclusion=f"IAM role {finding.resource_id} allows wildcard actions.",
                risk_interpretation="Grant least privilege: When you create IAM policies, grant only the permissions required to perform a task. Avoid wildcard (*) actions or resources in production policies.",
                recommendations=["Replace wildcard (*) actions with least-privilege permissions."],
                authoritative_chunk_ids=["AWS-IAM-LEAST-PRIV-0001"],
            )

    if ftype in ("BOLA", "BROKEN_OBJECT_LEVEL_AUTH") and rtype == "REST_ENDPOINT":
        if ev.get("auth_checked") is False:
            return RuleEvaluation(
                rule_id="RULE-API-BOLA",
                matched=True,
                conclusion=f"Endpoint {finding.resource_id} returned HTTP {ev.get('http_status', 200)} without object ownership check.",
                risk_interpretation="API1:2023 Broken Object Level Authorization (BOLA) occurs when endpoints fail to validate that the authenticated user is authorized to access the requested object ID.",
                recommendations=["Validate user authorization for the requested object ID."],
                authoritative_chunk_ids=["OWASP-API-TOP10-0002"],
            )

    if ftype in ("BROKEN_AUTH", "BROKEN_AUTHENTICATION") and rtype == "REST_ENDPOINT":
        if ev.get("token_expired") is True:
            return RuleEvaluation(
                rule_id="RULE-API-BROKEN-AUTH",
                matched=True,
                conclusion=f"Endpoint {finding.resource_id} accepted an expired authentication token.",
                risk_interpretation="API2:2023 Broken Authentication allows attackers to compromise tokens.",
                recommendations=["Reject expired tokens and enforce strict token validation."],
                authoritative_chunk_ids=["OWASP-API-TOP10-0002"],
            )

    if ftype in ("RATE_LIMIT", "RATE_LIMIT_TRIGGERED") and rtype == "REST_ENDPOINT":
        if ev.get("http_status") == 429:
            return RuleEvaluation(
                rule_id="RULE-API-RATE-LIMIT",
                matched=True,
                conclusion=f"Endpoint {finding.resource_id} returned HTTP 429 throttling as configured.",
                risk_interpretation="HTTP 429 Too Many Requests indicates active throttling.",
                recommendations=["No remediation required; rate limiting is active."],
                authoritative_chunk_ids=["OWASP-API-TOP10-0003"],
            )

    return None
