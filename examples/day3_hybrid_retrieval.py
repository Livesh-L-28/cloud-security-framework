"""Day 3 evaluation demonstration for Hybrid RAG retrieval (FAISS + BM25 + RRF)."""

from __future__ import annotations

from intelligence.rag.retriever import HybridRetriever

EVAL_QUERIES = [
    "How can an S3 bucket become publicly accessible?",
    "What is the principle of least privilege in AWS IAM?",
    "What is Broken Object Level Authorization?",
    "How can unrestricted API resource consumption be detected?",
    "What security controls are recommended by NIST for detecting incidents?",
]


def main() -> None:
    """Load persisted Hybrid RAG indexes and run evaluation queries."""
    retriever = HybridRetriever.from_disk()
    for idx, query in enumerate(EVAL_QUERIES, start=1):
        print(f"\n=== Query {idx}: {query} ===")
        response = retriever.retrieve(query, top_k=3)
        for rank, item in enumerate(response.results, start=1):
            print(
                f"  #{rank} [{item.chunk_id}] {item.document_title}\n"
                f"      URL: {item.source_url}\n"
                f"      Dense rank={item.dense_rank} | BM25 rank={item.bm25_rank} | "
                f"RRF={item.rrf_score:.6f}"
            )


if __name__ == "__main__":
    main()
