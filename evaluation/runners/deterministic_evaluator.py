"""Deterministic evaluation of Risk Scoring, Correlation, Claim Verification, Governance, and Audit."""

from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from intelligence.governance.approval import create_approval_request, review_approval
from intelligence.governance.audit import AuditTrail
from intelligence.governance.policy_engine import (
    PolicyDecisionType,
    evaluate_governance_policy,
)
from intelligence.llm.grounded_service import EvidenceCitation, GroundedSecurityAnalysis
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.metadata import SourceCategory
from intelligence.rag.retrieval_models import RerankedResultItem
from intelligence.threat_intelligence.correlation import correlate_findings
from intelligence.threat_intelligence.risk_scoring import (
    RiskLevel,
    calculate_risk_score,
)
from intelligence.verification.claim_verifier import verify_analysis_claims


def eval_risk_scoring() -> dict:
    """Test 25 deterministic risk combinations + boundary checks."""
    cases = [
        (0, 0, 0, 0, 0.0, RiskLevel.LOW),
        (29, 29, 29, 29, 29.0, RiskLevel.LOW),
        (30, 30, 30, 30, 30.0, RiskLevel.MEDIUM),
        (49, 49, 49, 49, 49.0, RiskLevel.MEDIUM),
        (50, 50, 50, 50, 50.0, RiskLevel.HIGH),
        (74, 74, 74, 74, 74.0, RiskLevel.HIGH),
        (75, 75, 75, 75, 75.0, RiskLevel.CRITICAL),
        (100, 100, 100, 100, 100.0, RiskLevel.CRITICAL),
        (95, 90, 80, 95, 90.5, RiskLevel.CRITICAL),
        (75, 50, 80, 90, 70.0, RiskLevel.HIGH),
    ]
    for i in range(15):
        s, e, im, c = (i * 7) % 101, (i * 5) % 101, (i * 3) % 101, (i * 9) % 101
        exp = round(0.4 * s + 0.3 * e + 0.2 * im + 0.1 * c, 2)
        lvl = (
            RiskLevel.LOW if exp < 30 else RiskLevel.MEDIUM if exp < 50 else RiskLevel.HIGH if exp < 75 else RiskLevel.CRITICAL
        )
        cases.append((s, e, im, c, exp, lvl))

    passed = 0
    for idx, (s, e, im, c, exp_score, exp_lvl) in enumerate(cases):
        res = calculate_risk_score(f"R-{idx}", s, e, im, c)
        if res.risk_score == exp_score and res.risk_level == exp_lvl:
            passed += 1
    return {"total": len(cases), "passed": passed, "accuracy": round(passed / len(cases), 4)}


def eval_correlation() -> dict:
    """Evaluate 20 cross-source correlation scenarios from security_eval.jsonl."""
    rows = [
        json.loads(line)
        for line in Path("evaluation/datasets/security_eval.jsonl").read_text().splitlines()
        if line.strip()
    ]
    corr_rows = [r for r in rows if r["category"] == "CORRELATION"]
    tp = fp = tn = fn = 0
    for r in corr_rows:
        f_objs = [FindingInput.model_validate(f) for f in r["findings"]]
        got = len(correlate_findings(f_objs)) > 0
        exp = r["expected_correlated"]
        if exp and got:
            tp += 1
        elif not exp and not got:
            tn += 1
        elif not exp and got:
            fp += 1
        else:
            fn += 1
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"total": len(corr_rows), "tp": tp, "tn": tn, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1}


def eval_claim_verification() -> dict:
    """Evaluate 20 claim verification cases."""
    rows = [
        json.loads(line)
        for line in Path("evaluation/datasets/claim_verification_eval.jsonl").read_text().splitlines()
        if line.strip()
    ]
    correct = 0
    for r in rows:
        cites = [EvidenceCitation.model_validate(c) for c in r["citations"]]
        analysis = GroundedSecurityAnalysis(
            finding_id="F-1" if r["public_access"] is not None else None,
            summary=r["summary"],
            observed_facts=[],
            potential_impact="Impact",
            evidence_citations=cites,
            recommendations=[],
            limitations=[],
            approval_required=False,
        )
        ev = []
        if r["evidence_text"]:
            ev.append(
                RerankedResultItem(
                    chunk_id="AWS-S3-BLOCK-PUB-E1085B-0006",
                    document_id="D1",
                    content=r["evidence_text"],
                    source_category=SourceCategory.AWS,
                    document_title="S3",
                    rrf_score=0.03,
                    rerank_score=5.0,
                )
            )
        finding = None
        if r["public_access"] is not None:
            finding = FindingInput(
                finding_id="F-1",
                source="AWS",
                resource_id="b-1",
                resource_type="S3",
                finding_type="PUBLIC_BUCKET",
                severity="HIGH",
                description="Bucket check.",
                confidence=0.9,
                timestamp=datetime(2026, 12, 10, 10, 0, tzinfo=UTC),
                evidence={"public_access": r["public_access"]},
            )
        rep = verify_analysis_claims(analysis, ev, finding=finding)
        got = rep.claims[0].status.value if rep.claims else "NONE"
        if got == r["expected_status"]:
            correct += 1
    return {"total": len(rows), "correct": correct, "accuracy": round(correct / len(rows), 4)}


def eval_governance_and_audit() -> dict:
    """Evaluate deterministic governance policy and audit tamper detection."""
    g1 = evaluate_governance_policy("G-1", 90.5, RiskLevel.CRITICAL, 0.95, False)
    g2 = evaluate_governance_policy("G-2", 90.5, RiskLevel.CRITICAL, 0.95, True)
    g3 = evaluate_governance_policy("G-3", 90.5, RiskLevel.CRITICAL, 0.95, True, approval_status="REJECTED")
    g4 = evaluate_governance_policy("G-4", 15.0, RiskLevel.LOW, 0.95, True)
    gov_ok = (
        g1.decision == PolicyDecisionType.REQUIRE_INVESTIGATION
        and g2.decision == PolicyDecisionType.REQUIRE_HUMAN_APPROVAL
        and g3.decision == PolicyDecisionType.BLOCK
        and g4.decision == PolicyDecisionType.ALLOW
        and not any(x.execution_allowed for x in (g1, g2, g3, g4))
    )

    trail = AuditTrail()
    trail.record("T-1", "actor", "A1", "S1", "ALLOW")
    trail.record("T-1", "actor", "A2", "S2", "ALLOW")
    valid_chain = trail.verify_integrity()
    trail._events[0] = trail._events[0].model_copy(update={"new_status": "TAMPERED"})
    tamper_detected = not trail.verify_integrity()

    req = create_approval_request("T-1", "Fix", "analyst1", PolicyDecisionType.REQUIRE_HUMAN_APPROVAL)
    apr = review_approval(req, approved=True, reviewer_identity="approver1")
    return {
        "governance_policy_passed": gov_ok,
        "audit_valid_chain": valid_chain,
        "audit_tamper_detected": tamper_detected,
        "approval_transition_ok": apr.approval_status.value == "APPROVED",
    }


def main() -> None:
    report = {
        "risk_scoring": eval_risk_scoring(),
        "correlation": eval_correlation(),
        "claim_verification": eval_claim_verification(),
        "governance_and_audit": eval_governance_and_audit(),
    }
    Path("evaluation/reports/test_results.json").write_text(json.dumps(report, indent=2))
    with Path("evaluation/reports/test_results.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["suite", "metric", "value"])
        for suite, metrics in report.items():
            for k, v in metrics.items():
                w.writerow([suite, k, v])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
