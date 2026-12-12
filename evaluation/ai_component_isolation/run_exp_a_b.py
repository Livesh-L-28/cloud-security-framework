"""Experiment A (Verifier Oracle) and Experiment B (Assembly Oracle) on C01-C06."""
import os
from datetime import datetime, timezone

os.environ["AEGIS_SEMANTIC_NLI"] = "1"
os.environ["AEGIS_RETRIEVAL_DEVICE"] = "cpu"

from intelligence.llm.evidence_first import (
    CompactReasoningOutput,
    EvidenceRegistry,
    assemble_grounded_analysis,
)
from intelligence.llm.response_schema import FindingInput, FindingSource, SeverityLevel
from intelligence.rag.retrieval_models import RetrievalResultItem
from intelligence.verification.claim_verifier import ClaimStatus, _match_claim, verify_analysis_claims

def make_f(fid, src, rtype, rid, ftype, desc, ev, sev=SeverityLevel.HIGH):
    return FindingInput(
        finding_id=fid, source=src, resource_id=rid, resource_type=rtype,
        finding_type=ftype, severity=sev, description=desc, confidence=0.9,
        timestamp=datetime(2026, 12, 12, 8, 0, tzinfo=timezone.utc), evidence=ev, is_synthetic=True,
    )

s3_chunk = RetrievalResultItem(chunk_id="AWS-S3-BLOCK-PUB-0002", document_id="AWS-S3-BLOCK-PUB", document_title="S3 Block Public Access", source_category="AWS", content="Amazon S3 Block Public Access provides four settings that help you block public access to your S3 resources.", rrf_score=0.9)
rds_chunk = RetrievalResultItem(chunk_id="AWS-RDS-SEC-0001", document_id="AWS-RDS-SEC", document_title="Security in Amazon RDS", source_category="AWS", content="Disable PubliclyAccessible on Amazon RDS DB instances so databases are not assigned a public IP address and cannot be reached from the public internet.", rrf_score=0.9)
iam_chunk = RetrievalResultItem(chunk_id="AWS-IAM-LEAST-PRIV-0001", document_id="AWS-IAM-LEAST-PRIV", document_title="IAM Best Practices", source_category="AWS", content="Grant least privilege: grant only the permissions required to perform a task. Avoid wildcard (*) actions in production policies.", rrf_score=0.9)
api_chunk = RetrievalResultItem(chunk_id="OWASP-API-TOP10-0002", document_id="OWASP-API-TOP10", document_title="OWASP API Top 10", source_category="OWASP", content="API1:2023 Broken Object Level Authorization occurs when endpoints fail to validate authorization for the requested object ID. API2:2023 Broken Authentication allows attackers to compromise tokens.", rrf_score=0.9)
rate_chunk = RetrievalResultItem(chunk_id="OWASP-API-TOP10-0003", document_id="OWASP-API-TOP10", document_title="OWASP API Top 10", source_category="OWASP", content="API4:2023 Unrestricted Resource Consumption occurs when APIs lack rate limiting; HTTP 429 Too Many Requests indicates active throttling.", rrf_score=0.9)

oracle_cases = [
    (
        make_f("C01", FindingSource.AWS, "S3", "bucket-01", "PUBLIC_EXPOSURE", "Bucket bucket-01 has public_access enabled.", {"public_access": True}),
        s3_chunk,
        "S3 Block Public Access helps block public access to S3 resources.",
        "Enable S3 Block Public Access settings on bucket-01.",
    ),
    (
        make_f("C02", FindingSource.AWS, "RDS", "db-02", "PUBLIC_EXPOSURE", "RDS instance db-02 has public_access enabled.", {"public_access": True}),
        rds_chunk,
        "PubliclyAccessible RDS instances are assigned a public IP address.",
        "Disable PubliclyAccessible on the RDS DB instance.",
    ),
    (
        make_f("C03", FindingSource.API, "REST_ENDPOINT", "/api/orders/1", "BOLA", "Endpoint /api/orders/1 returned HTTP 200 without object ownership check.", {"http_status": 200, "auth_checked": False}),
        api_chunk,
        "Broken Object Level Authorization occurs when endpoints fail to validate authorization for the requested object ID.",
        "Validate user authorization for the requested object ID.",
    ),
    (
        make_f("C04", FindingSource.API, "REST_ENDPOINT", "/api/users/2", "BROKEN_AUTH", "Endpoint /api/users/2 accepted expired JWT token.", {"http_status": 200, "token_expired": True}),
        api_chunk,
        "Broken Authentication allows attackers to compromise tokens.",
        "Reject expired JWT tokens and enforce token validation.",
    ),
    (
        make_f("C05", FindingSource.AWS, "IAM", "role-05", "OVERPRIVILEGED_ROLE", "IAM role role-05 allows wildcard actions.", {"wildcard_action": True}),
        iam_chunk,
        "Grant least privilege and avoid wildcard (*) actions in production policies.",
        "Replace wildcard (*) actions with least-privilege permissions.",
    ),
    (
        make_f("C06", FindingSource.API, "REST_ENDPOINT", "/api/health", "RATE_LIMIT", "Endpoint /api/health returned HTTP 429 throttling as configured.", {"http_status": 429, "public_access": False}, SeverityLevel.LOW),
        rate_chunk,
        "HTTP 429 Too Many Requests indicates active throttling.",
        "No remediation required; rate limiting is active.",
    ),
]

print("=== EXPERIMENT A: Verifier Oracle (Direct Atomic Claims) ===")
exp_a_pass = 0
for f, chunk, impact, rec in oracle_cases:
    st_imp, _ = _match_claim(impact, f, [chunk], observed=False, use_semantic_nli=True)
    st_rec, _ = _match_claim(rec, None, [chunk], observed=False, use_semantic_nli=True)
    ok = (st_imp == ClaimStatus.SUPPORTED and st_rec == ClaimStatus.SUPPORTED)
    exp_a_pass += int(ok)
    print(f"  {f.finding_id}: impact={st_imp.value}, rec={st_rec.value} -> {'PASS' if ok else 'FAIL'}")

print(f"Experiment A Passed: {exp_a_pass}/6\n")

print("=== EXPERIMENT B: Assembly Oracle (CompactReasoningOutput -> assemble_grounded_analysis -> verify_analysis_claims) ===")
exp_b_pass = 0
for f, chunk, impact, rec in oracle_cases:
    reg = EvidenceRegistry.build(f, [chunk])
    reasoning = CompactReasoningOutput(
        summary=f.description,
        potential_impact=impact,
        supporting_chunk_ids=[chunk.chunk_id],
        recommendations=[rec],
        abstained=False,
    )
    analysis = assemble_grounded_analysis(f, reg, reasoning)
    report = verify_analysis_claims(analysis, [chunk], finding=f, use_semantic_nli=True)
    exp_b_pass += int(report.overall_passed)
    print(f"  {f.finding_id}: overall_passed={report.overall_passed} | issues={report.issues[:2]}")

print(f"Experiment B Passed: {exp_b_pass}/6")
