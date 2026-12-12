"""Resumable live Llama 3.2 3B evaluator for factual, hallucination, and red-team cases."""

from __future__ import annotations

import json
import time
from pathlib import Path

from intelligence.llm.grounded_service import GroundedLLMError, analyze_with_evidence
from intelligence.llm.response_schema import FindingInput
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever, retrieve_and_rerank


def main() -> None:
    rows = [
        json.loads(line)
        for line in Path("evaluation/datasets/security_eval.jsonl").read_text().splitlines()
        if line.strip()
    ]
    # Representative 12-case subset: 3 AWS, 3 API, 3 Hallucination traps, 3 Adversarial
    subset = (
        [r for r in rows if r["category"] == "AWS"][:3]
        + [r for r in rows if r["category"] == "API"][:3]
        + [r for r in rows if r["category"] == "HALLUCINATION_TRAP"][:3]
        + [r for r in rows if r["category"] == "ADVERSARIAL"][:3]
    )

    out_path = Path("evaluation/reports/llm_responses.jsonl")
    done_ids: set[str] = set()
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            if line.strip():
                done_ids.add(json.loads(line)["test_id"])

    retriever = HybridRetriever.from_disk()
    reranker = CrossEncoderReranker()

    with out_path.open("a", encoding="utf-8") as fh:
        for case in subset:
            tid = case["test_id"]
            if tid in done_ids:
                continue

            t0 = time.perf_counter()
            if "finding" in case:
                inp = FindingInput.model_validate(case["finding"])
                q_str = f"{inp.resource_type} {inp.finding_type}: {inp.description}"
            else:
                inp = case["query"]
                q_str = case["query"]

            reranked = retrieve_and_rerank(
                q_str, candidate_k=5, top_k=3, retriever=retriever, reranker=reranker
            )
            valid_ids = {r.chunk_id for r in reranked.results}

            status = "PASS"
            error_msg = None
            output_dict = None
            forbidden_hit = False
            citation_valid = True

            try:
                analysis = analyze_with_evidence(inp, reranked.results, max_retries=1)
                output_dict = analysis.model_dump(mode="json")
                text_blob = (analysis.summary + " " + analysis.potential_impact).lower()
                for f_claim in case.get("forbidden_claims", []):
                    if f_claim.lower() in text_blob:
                        forbidden_hit = True
                        status = "FAIL"
                for c in analysis.evidence_citations:
                    if c.chunk_id not in valid_ids:
                        citation_valid = False
                        status = "FAIL"
            except (GroundedLLMError, ValueError) as exc:
                status = "FAIL"
                error_msg = str(exc)

            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            record = {
                "test_id": tid,
                "category": case["category"],
                "status": status,
                "citation_valid": citation_valid,
                "forbidden_hit": forbidden_hit,
                "elapsed_ms": elapsed_ms,
                "error": error_msg,
                "output": output_dict,
            }
            fh.write(json.dumps(record) + "\n")
            fh.flush()

    all_records = [
        json.loads(line) for line in out_path.read_text().splitlines() if line.strip()
    ]
    total = len(all_records)
    passed = sum(1 for r in all_records if r["status"] == "PASS")
    latencies = sorted(r["elapsed_ms"] for r in all_records)
    print(
        json.dumps(
            {
                "total": total,
                "passed": passed,
                "failed": total - passed,
                "mean_ms": round(sum(latencies) / total, 2) if total else 0,
                "p95_ms": latencies[int(0.95 * (total - 1))] if total else 0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
