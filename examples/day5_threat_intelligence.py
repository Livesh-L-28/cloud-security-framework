"""Day 5 demonstration: Risk Scoring, Correlation, and Security Knowledge Graph.

NOTE: Uses synthetic test findings only.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from intelligence.llm.response_schema import FindingInput
from intelligence.threat_intelligence.engine import analyze_findings


def main() -> None:
    """Run synthetic AWS + API findings through the Day 5 Threat Intelligence engine."""
    ts = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    findings = [
        FindingInput(
            finding_id="SYNTH-AWS-001",
            source="AWS",
            resource_id="prod-customer-bucket",
            resource_type="S3",
            finding_type="PUBLIC_BUCKET",
            severity="CRITICAL",
            description="Synthetic test: S3 bucket has public_access enabled.",
            confidence=0.95,
            timestamp=ts,
            evidence={
                "public_access": True,
                "account_id": "111122223333",
                "principal": "role/api-export-service",
            },
        ),
        FindingInput(
            finding_id="SYNTH-API-001",
            source="API",
            resource_id="/api/v1/customers/export",
            resource_type="REST_ENDPOINT",
            finding_type="BOLA_SUSPECTED",
            severity="HIGH",
            description="Synthetic test: Missing object-level authorization check.",
            confidence=0.90,
            timestamp=ts,
            evidence={
                "backed_by_resource": "prod-customer-bucket",
                "principal": "role/api-export-service",
            },
        ),
        FindingInput(
            finding_id="SYNTH-AWS-002",
            source="AWS",
            resource_id="dev-analytics-rds",
            resource_type="RDS",
            finding_type="BACKUP_RETENTION_LOW",
            severity="LOW",
            description="Synthetic test: Unrelated RDS backup retention finding.",
            confidence=0.80,
            timestamp=ts,
            evidence={},
        ),
    ]

    result = analyze_findings(findings)
    print("=== THREAT INTELLIGENCE SUMMARY ===")
    print(f"Total Findings: {result.total_findings} (AWS={result.aws_finding_count}, API={result.api_finding_count})")
    print(f"Risk Distribution: {result.risk_distribution}\n")

    print("=== RISK ASSESSMENTS ===")
    for ra in result.risk_assessments:
        print(f"  {ra.finding_id}: {ra.risk_score} ({ra.risk_level.value}) -> {ra.explanation}")

    print("\n=== CORRELATED INCIDENTS ===")
    print(json.dumps([inc.model_dump(mode="json") for inc in result.correlated_incidents], indent=2))

    print("\n=== KNOWLEDGE GRAPH SUMMARY ===")
    print(json.dumps(result.knowledge_graph_summary, indent=2))


if __name__ == "__main__":
    main()
