"""Unit tests for vector_store.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from intelligence.rag.metadata import ChunkMetadata, ProcessedChunk, SourceCategory
from intelligence.rag.retrieval_models import RetrievalFilters
from intelligence.rag.vector_store import FaissVectorStore, VectorStoreError


def _chunk(cid: str, cat: SourceCategory = SourceCategory.AWS, text: str = "S3") -> ProcessedChunk:
    return ProcessedChunk(
        text=text,
        metadata=ChunkMetadata(
            chunk_id=cid,
            document_id="DOC-1",
            source_category=cat,
            document_title="Doc",
            filename="doc.html",
            threat_category="Cloud Misconfiguration",
            chunk_index=1,
            char_count=len(text),
        ),
    )


def test_vector_store_build_search_persist_and_reload(tmp_path: Path) -> None:
    """FAISS store should rank by cosine similarity, persist, and reload cleanly."""
    chunks = [_chunk("C-1", SourceCategory.AWS, "S3"), _chunk("C-2", SourceCategory.OWASP, "API")]
    vecs = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)

    store = FaissVectorStore()
    store.build(chunks, vecs)
    store.save(tmp_path)

    reloaded = FaissVectorStore.load(tmp_path)
    assert reloaded.size == 2

    hits = reloaded.search(np.array([1.0, 0.0], dtype=np.float32), top_k=2)
    assert hits[0][0].metadata.chunk_id == "C-1"
    assert hits[0][1] == 1

    filtered = reloaded.search(
        np.array([1.0, 0.0], dtype=np.float32),
        top_k=2,
        filters=RetrievalFilters(source_category=SourceCategory.OWASP),
    )
    assert len(filtered) == 1
    assert filtered[0][0].metadata.chunk_id == "C-2"


def test_vector_store_duplicate_id_and_empty_index() -> None:
    """Duplicate chunk IDs should raise VectorStoreError; empty index returns []."""
    empty_store = FaissVectorStore()
    assert empty_store.search(np.array([1.0, 0.0], dtype=np.float32)) == []

    with pytest.raises(VectorStoreError, match="Duplicate chunk_id"):
        empty_store.build(
            [_chunk("DUP-1"), _chunk("DUP-1")],
            np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32),
        )
