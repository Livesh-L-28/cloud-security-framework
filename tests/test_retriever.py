"""Unit tests for retriever.py."""

from __future__ import annotations

from unittest.mock import MagicMock

import numpy as np
import pytest

from intelligence.rag.keyword_search import BM25KeywordSearch
from intelligence.rag.metadata import ChunkMetadata, ProcessedChunk, SourceCategory
from intelligence.rag.retriever import HybridRetriever
from intelligence.rag.vector_store import FaissVectorStore


def _chunk(cid: str, cat: SourceCategory, text: str) -> ProcessedChunk:
    return ProcessedChunk(
        text=text,
        metadata=ChunkMetadata(
            chunk_id=cid,
            document_id=f"DOC-{cid}",
            source_category=cat,
            document_title=f"{cat.value} Guide",
            source_url="https://example.com/doc",
            filename="doc.html",
            threat_category="Cloud Misconfiguration",
            chunk_index=1,
            char_count=len(text),
        ),
    )


def test_hybrid_retriever_filters_and_invalid_query() -> None:
    """HybridRetriever should enforce metadata filters and reject empty queries."""
    c1 = _chunk("C-1", SourceCategory.AWS, "S3 public bucket access")
    c2 = _chunk("C-2", SourceCategory.OWASP, "Broken Object Level Authorization")

    engine = MagicMock()
    engine.encode_query.return_value = np.array([1.0, 0.0], dtype=np.float32)

    vs = FaissVectorStore()
    vs.build([c1, c2], np.array([[1.0, 0.0], [0.5, 0.5]], dtype=np.float32))

    bm25 = BM25KeywordSearch()
    bm25.build([c1, c2])

    retriever = HybridRetriever(engine, vs, bm25)
    resp = retriever.retrieve("S3 public bucket", top_k=5, filters={"source_category": "AWS"})
    assert resp.total_results == 1
    assert resp.results[0].chunk_id == "C-1"
    assert resp.results[0].source_url == "https://example.com/doc"

    with pytest.raises(ValueError, match="Query cannot be empty"):
        retriever.retrieve("   ")
