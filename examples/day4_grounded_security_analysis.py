"""Day 4 demonstration: Hybrid retrieval -> CrossEncoder reranking -> Grounded Llama 3.2 3B.

NOTE: This is a demonstration script, not a formal ground-truth benchmark.
"""

from __future__ import annotations

from intelligence.llm.grounded_service import GroundedLLMError, analyze_with_evidence
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever


def main() -> None:
    """Run before/after reranking comparison and grounded LLM analysis."""
    query = "How can an S3 bucket become publicly accessible?"
    print(f"=== QUERY ===\n{query}\n")

    retriever = HybridRetriever.from_disk()
    reranker = CrossEncoderReranker()

    hybrid_resp = retriever.retrieve(query, top_k=5)
    print("=== BEFORE RERANKING (Hybrid RRF Top 5) ===")
    for rank, item in enumerate(hybrid_resp.results, start=1):
        print(f"  #{rank} [{item.chunk_id}] RRF={item.rrf_score:.6f} | {item.source_url}")

    reranked = reranker.rerank(query, hybrid_resp.results, top_k=3)
    print("\n=== AFTER RERANKING (CrossEncoder Top 3) ===")
    for rank, item in enumerate(reranked, start=1):
        print(
            f"  #{rank} [{item.chunk_id}] RerankScore={item.rerank_score:.4f} "
            f"| {item.source_url}"
        )

    print("\n=== GROUNDED LLAMA 3.2 3B ANALYSIS ===")
    try:
        analysis = analyze_with_evidence(query, reranked)
        print(analysis.model_dump_json(indent=2))
    except GroundedLLMError as exc:
        print(f"Grounded analysis failed: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
