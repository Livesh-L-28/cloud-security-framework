"""Day 1 demonstration script for the local LLM-powered security analyst.

NOTE: Uses synthetic demonstration data only.
"""

from __future__ import annotations

import json

from intelligence.llm import FindingInput, LLMServiceError, analyze_finding


def main() -> None:
    """Run a synthetic AWS S3 finding through the local Llama 3.2 3B analyst."""
    synthetic_finding = {
        "finding_id": "FIND-001",
        "source": "AWS",
        "resource_id": "bucket-001",
        "resource_type": "S3",
        "finding_type": "PUBLIC_BUCKET",
        "severity": "HIGH",
        "description": "Public access is enabled on the storage bucket.",
        "confidence": 0.95,
        "timestamp": "2026-12-09T10:00:00Z",
        "evidence": {
            "public_access": True,
        },
    }

    print("=== SYNTHETIC DEMONSTRATION FINDING ===")
    print(json.dumps(synthetic_finding, indent=2))
    print("\nAnalyzing with local Ollama (llama3.2:3b)...\n")

    finding = FindingInput.model_validate(synthetic_finding)
    try:
        analysis = analyze_finding(finding)
    except LLMServiceError as exc:
        print(f"Analysis failed: {exc}")
        raise SystemExit(1) from exc

    print("=== STRUCTURED SECURITY ANALYSIS ===")
    print(analysis.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
