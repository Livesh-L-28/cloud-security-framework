"""Unit tests for fusion.py (Reciprocal Rank Fusion)."""

from __future__ import annotations

import pytest

from intelligence.rag.fusion import reciprocal_rank_fusion
from intelligence.rag.metadata import ChunkMetadata, ProcessedChunk, SourceCategory


def _chunk(cid: str) -> ProcessedChunk:
    return ProcessedChunk(
        text=f"Content for {cid}",
        metadata=ChunkMetadata(
            chunk_id=cid,
            document_id="DOC-1",
            source_category=SourceCategory.AWS,
            document_title="AWS Doc",
            source_url="https://docs.aws.amazon.com/security/",
            filename="aws.html",
            threat_category="Cloud Misconfiguration",
            chunk_index=1,
            char_count=15,
        ),
    )


def test_rrf_merges_deduplicates_and_preserves_scores() -> None:
    """RRF should combine dense and BM25 ranks, deduplicate, and preserve metadata."""
    c1, c2, c3 = _chunk("C-1"), _chunk("C-2"), _chunk("C-3")
    dense = [(c1, 1, 0.9), (c2, 2, 0.8)]
    bm25 = [(c2, 1, 5.0), (c3, 2, 3.0)]

    fused = reciprocal_rank_fusion(dense, bm25, k=60, top_k=3)
    assert [item.chunk_id for item in fused] == ["C-2", "C-1", "C-3"]

    c2_item = fused[0]
    assert c2_item.dense_rank == 2
    assert c2_item.bm25_rank == 1
    assert c2_item.rrf_score == pytest.approx((1 / 62) + (1 / 61))
    assert c2_item.source_url == "https://docs.aws.amazon.com/security/"
