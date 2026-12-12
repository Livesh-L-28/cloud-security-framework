"""Day 6 demonstration: Six-agent LangGraph security intelligence & governance workflow.

NOTE: Uses synthetic demonstration findings only.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from intelligence.agents.graph import run_security_workflow
from intelligence.llm.response_schema import FindingInput


def main() -> None:
    """Run synthetic AWS + API findings through the six-agent LangGraph pipeline."""
    ts = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)
    findings = [
        FindingInput(
            finding_id="SYNTH-AWS-001",
            source="AWS",
            resource_id="prod-customer-bucket",
            resource_type="S3",
            finding_type="PUBLIC_BUCKET",
            severity="CRITICAL",
            description="Synthetic test: Public access is enabled on the S3 bucket.",
            confidence=0.95,
            timestamp=ts,
            evidence={"public_access": True, "principal": "role/api-export-service"},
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
    ]

    result = run_security_workflow(findings)

    print("=== RISK ASSESSMENTS ===")
    for ra in result.get("risk_assessments", []):
        print(f"  {ra.finding_id}: {ra.risk_score} ({ra.risk_level.value})")

    print("\n=== CORRELATED INCIDENTS ===")
    print(
        json.dumps(
            [inc.model_dump(mode="json") for inc in result.get("correlated_incidents", [])],
            indent=2,
        )
    )

    print("\n=== VERIFICATION ===")
    print(
        f"  passed={result.get('verification_passed')} | "
        f"issues={result.get('verification_issues')}"
    )

    print("\n=== GOVERNANCE DECISIONS ===")
    print(
        json.dumps(
            [dec.model_dump(mode="json") for dec in result.get("governance_decisions", [])],
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
