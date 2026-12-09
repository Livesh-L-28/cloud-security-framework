"""Reciprocal Rank Fusion (RRF) for combining dense and BM25 retrieval rankings."""

from __future__ import annotations

from intelligence.rag.metadata import ProcessedChunk
from intelligence.rag.retrieval_models import RetrievalResultItem


def reciprocal_rank_fusion(
    dense_results: list[tuple[ProcessedChunk, int, float]],
    bm25_results: list[tuple[ProcessedChunk, int, float]],
    k: int = 60,
    top_k: int | None = None,
) -> list[RetrievalResultItem]:
    """Merge dense and BM25 rankings using RRF: sum(1 / (k + rank))."""
    if k < 0:
        raise ValueError("RRF constant k must be >= 0")

    merged: dict[str, dict] = {}

    for chunk, rank, score in dense_results:
        cid = chunk.metadata.chunk_id
        entry = merged.setdefault(
            cid,
            {
                "chunk": chunk,
                "dense_rank": None,
                "dense_score": None,
                "bm25_rank": None,
                "bm25_score": None,
                "rrf_score": 0.0,
            },
        )
        entry["dense_rank"] = rank
        entry["dense_score"] = score
        entry["rrf_score"] += 1.0 / (k + rank)

    for chunk, rank, score in bm25_results:
        cid = chunk.metadata.chunk_id
        entry = merged.setdefault(
            cid,
            {
                "chunk": chunk,
                "dense_rank": None,
                "dense_score": None,
                "bm25_rank": None,
                "bm25_score": None,
                "rrf_score": 0.0,
            },
        )
        entry["bm25_rank"] = rank
        entry["bm25_score"] = score
        entry["rrf_score"] += 1.0 / (k + rank)

    ranked = sorted(
        merged.values(),
        key=lambda item: (-item["rrf_score"], item["chunk"].metadata.chunk_id),
    )

    if top_k is not None:
        ranked = ranked[:top_k]

    items: list[RetrievalResultItem] = []
    for entry in ranked:
        chunk: ProcessedChunk = entry["chunk"]
        meta = chunk.metadata
        items.append(
            RetrievalResultItem(
                chunk_id=meta.chunk_id,
                document_id=meta.document_id,
                content=chunk.text,
                source_category=meta.source_category,
                document_title=meta.document_title,
                source_url=meta.source_url,
                section=meta.section,
                page_number=meta.page_number,
                dense_rank=entry["dense_rank"],
                dense_score=entry["dense_score"],
                bm25_rank=entry["bm25_rank"],
                bm25_score=entry["bm25_score"],
                rrf_score=entry["rrf_score"],
            )
        )

    return items
