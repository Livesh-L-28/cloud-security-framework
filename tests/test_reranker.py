"""Unit tests for reranker.py."""

from __future__ import annotations

from unittest.mock import MagicMock

from intelligence.rag.metadata import SourceCategory
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retrieval_models import RetrievalResultItem


def _candidate(cid: str, rrf: float) -> RetrievalResultItem:
    return RetrievalResultItem(
        chunk_id=cid,
        document_id=f"DOC-{cid}",
        content=f"Security guidance for {cid}",
        source_category=SourceCategory.AWS,
        document_title="AWS S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        section="Block Public Access",
        page_number=2,
        dense_rank=1,
        dense_score=0.9,
        bm25_rank=2,
        bm25_score=3.5,
        rrf_score=rrf,
    )


def test_reranker_sorts_by_score_preserves_metadata_and_top_k() -> None:
    """Reranker should reorder candidates by cross-encoder score and preserve metadata."""
    reranker = CrossEncoderReranker(model_name="mock-reranker")
    mock_model = MagicMock()
    mock_model.predict.return_value = [0.2, 0.95, 0.6]
    reranker._model = mock_model

    candidates = [_candidate("C-1", 0.03), _candidate("C-2", 0.02), _candidate("C-3", 0.01)]
    results = reranker.rerank("S3 public access", candidates, top_k=2)

    assert len(results) == 2
    assert [r.chunk_id for r in results] == ["C-2", "C-3"]
    assert results[0].rerank_score == 0.95
    assert results[0].source_url == "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html"
    assert results[0].section == "Block Public Access"
    assert results[0].page_number == 2


def test_reranker_empty_candidates() -> None:
    """Empty candidate list should return [] without calling the model."""
    reranker = CrossEncoderReranker(model_name="mock-reranker")
    assert reranker.rerank("S3 public access", [], top_k=5) == []
