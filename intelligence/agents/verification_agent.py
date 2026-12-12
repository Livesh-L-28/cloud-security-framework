"""Verify finalized investigations against finding-scoped evidence."""

import logging
import os
from collections import Counter
from typing import Any

from intelligence.agents.state import InvestigationStatus, SecurityGraphState
from intelligence.verification.claim_verifier import ClaimStatus, verify_analysis_claims
from intelligence.verification.recommendation_validator import validate_recommendations


def verification_agent(state: SecurityGraphState) -> dict[str, Any]:
    findings = {row.finding_id: row for row in state.get("findings", [])}
    investigations = state.get("investigations", [])
    counts = Counter(row.finding_id for row in investigations)
    by_id = {row.finding_id: row for row in investigations}
    statuses = dict(state.get("investigation_statuses", {}))
    scoped = state.get("evidence_by_finding")
    issues_by_finding = {}
    global_issues = [
        "Unexpected investigation identifier."
        for identifier in counts if identifier not in findings
    ]
    for identifier, finding in findings.items():
        status = statuses.get(identifier, InvestigationStatus.COMPLETED_UNVERIFIED)
        if identifier in state.get("retrieval_errors", {}):
            status = InvestigationStatus.FAILED
        issues = list(state.get("verification_issues_by_finding", {}).get(identifier, [])) if status == InvestigationStatus.INSUFFICIENT_EVIDENCE else []
        if status in (InvestigationStatus.FAILED, InvestigationStatus.RETRY_EXHAUSTED):
            issues.append(f"{identifier}: investigation ended with {status.value}.")
        elif counts[identifier] != 1:
            issues.append(f"{identifier}: expected exactly one investigation.")
            status = InvestigationStatus.FAILED
        elif status not in (InvestigationStatus.VERIFIED, InvestigationStatus.INSUFFICIENT_EVIDENCE):
            evidence = scoped.get(identifier, []) if scoped is not None else state.get("retrieved_evidence", [])
            inv = by_id[identifier]
            try:
                claims = verify_analysis_claims(
                    inv,
                    evidence,
                    finding=finding,
                    use_semantic_nli=os.getenv("AEGIS_SEMANTIC_NLI", "0") == "1",
                )
                recommendations = validate_recommendations(inv.recommendations, finding=finding)
                issues.extend(claims.issues)
                issues.extend(recommendations.issues)
                is_abstained = bool(inv.limitations)
                if claims.overall_passed and recommendations.all_valid and not is_abstained:
                    status = InvestigationStatus.VERIFIED
                elif is_abstained or not any(
                    claim.status in (ClaimStatus.CONTRADICTED, ClaimStatus.UNSUPPORTED, ClaimStatus.IRRELEVANT_CITATION)
                    for claim in claims.claims
                ) and any(claim.status == ClaimStatus.INSUFFICIENT_EVIDENCE for claim in claims.claims):
                    status = InvestigationStatus.INSUFFICIENT_EVIDENCE
                elif state.get("investigation_retries", 0) >= state.get("max_investigation_retries", 0):
                    status = InvestigationStatus.RETRY_EXHAUSTED
                else:
                    status = InvestigationStatus.COMPLETED_UNVERIFIED
                if status != InvestigationStatus.VERIFIED and not issues:
                    issues.append(f"{identifier}: verification did not establish support.")
            except Exception:
                logging.getLogger(__name__).exception("Verification failed for %s", identifier)
                issues.append(f"{identifier}: verifier failed.")
                status = InvestigationStatus.FAILED
        if global_issues and status == InvestigationStatus.VERIFIED:
            status = InvestigationStatus.FAILED
        statuses[identifier] = status
        issues_by_finding[identifier] = issues

    return {
        "verification_passed": bool(findings) and not global_issues and all(
            statuses[identifier] == InvestigationStatus.VERIFIED for identifier in findings
        ),
        "investigation_statuses": statuses,
        "verification_issues": global_issues + [
            issue for issues in issues_by_finding.values() for issue in issues
        ],
        "verification_issues_by_finding": issues_by_finding,
    }
