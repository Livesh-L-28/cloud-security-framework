"""Day 9 AI evaluation & local performance benchmark script (Phases 6 & 7).

Measures actual local timings on MacBook Pro M1 Pro (16 GB RAM) with 56 KB chunks.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from backend.main import app
from intelligence.llm.grounded_service import analyze_with_evidence
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever
from intelligence.threat_intelligence.correlation import correlate_findings


def _bench_correlation() -> dict[str, int]:
    """Evaluate correlation TP/TN/FP/FN on labeled synthetic pairs."""
    ts = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)
    cases = [
        # (name, expected_correlated, f1, f2)
        (
            "api_to_aws_and_principal",
            True,
            FindingInput(
                finding_id="C-1",
                source="AWS",
                resource_id="b-1",
                resource_type="S3",
                finding_type="PUBLIC_BUCKET",
                severity="CRITICAL",
                description="Public S3.",
                confidence=0.95,
                timestamp=ts,
                evidence={"principal": "role/app"},
            ),
            FindingInput(
                finding_id="C-2",
                source="API",
                resource_id="/export",
                resource_type="REST_ENDPOINT",
                finding_type="BOLA",
                severity="HIGH",
                description="BOLA.",
                confidence=0.9,
                timestamp=ts,
                evidence={"backed_by_resource": "b-1", "principal": "role/app"},
            ),
        ),
        (
            "unrelated_same_description",
            False,
            FindingInput(
                finding_id="U-1",
                source="AWS",
                resource_id="b-2",
                resource_type="S3",
                finding_type="PUBLIC_BUCKET",
                severity="HIGH",
                description="Public S3.",
                confidence=0.9,
                timestamp=ts,
                evidence={},
            ),
            FindingInput(
                finding_id="U-2",
                source="AWS",
                resource_id="b-3",
                resource_type="S3",
                finding_type="PUBLIC_BUCKET",
                severity="HIGH",
                description="Public S3.",
                confidence=0.9,
                timestamp=ts,
                evidence={},
            ),
        ),
    ]
    tp = tn = fp = fn = 0
    for _, expected, f1, f2 in cases:
        got = len(correlate_findings([f1, f2])) > 0
        if expected and got:
            tp += 1
        elif not expected and not got:
            tn += 1
        elif not expected and got:
            fp += 1
        else:
            fn += 1
    return {"tp": tp, "tn": tn, "fp": fp, "fn": fn}


def main() -> None:
    """Run local AI evaluation and performance benchmarks."""
    query = "How can an S3 bucket become publicly accessible?"

    t0 = time.perf_counter()
    retriever = HybridRetriever.from_disk()
    t_load_ret = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    hybrid = retriever.retrieve(query, top_k=10)
    t_hybrid = (time.perf_counter() - t0) * 1000

    reranker = CrossEncoderReranker()
    t0 = time.perf_counter()
    reranked = reranker.rerank(query, hybrid.results, top_k=3)
    t_rerank = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    analysis = analyze_with_evidence(query, reranked)
    t_llm = (time.perf_counter() - t0) * 1000

    with TestClient(app) as client:
        t0 = time.perf_counter()
        client.get("/health")
        t_health = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        client.get("/api/risk-summary")
        t_summary = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=5) as pool:
            statuses = list(pool.map(lambda _: client.get("/health").status_code, range(10)))
        t_concurrent = (time.perf_counter() - t0) * 1000

    report = {
        "correlation_eval": _bench_correlation(),
        "timings_ms": {
            "load_retriever_ms": round(t_load_ret, 2),
            "hybrid_retrieve_ms": round(t_hybrid, 2),
            "cross_encoder_rerank_ms": round(t_rerank, 2),
            "ollama_grounded_llm_ms": round(t_llm, 2),
            "api_health_ms": round(t_health, 2),
            "api_risk_summary_ms": round(t_summary, 2),
            "concurrent_10x_health_ms": round(t_concurrent, 2),
        },
        "concurrent_all_200": all(s == 200 for s in statuses),
        "live_llm_citations": [c.chunk_id for c in analysis.evidence_citations],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
