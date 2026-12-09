"""Unit tests for keyword_search.py."""

from __future__ import annotations

from pathlib import Path

from intelligence.rag.keyword_search import BM25KeywordSearch, tokenize_technical_text
from intelligence.rag.metadata import ChunkMetadata, ProcessedChunk, SourceCategory
from intelligence.rag.retrieval_models import RetrievalFilters


def _chunk(cid: str, cat: SourceCategory, text: str) -> ProcessedChunk:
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


def test_technical_tokenization_preserves_identifiers() -> None:
    """IAM actions, API paths, and config keys should remain intact."""
    tokens = tokenize_technical_text("Deny s3:GetObject on /api/v1/users with aws:SecureTransport")
    assert "s3:getobject" in tokens
    assert "/api/v1/users" in tokens
    assert "aws:securetransport" in tokens


def test_bm25_exact_match_filter_and_persistence(tmp_path: Path) -> None:
    """BM25 should rank exact keyword matches highest and persist/reload."""
    chunks = [
        _chunk("C-1", SourceCategory.AWS, "IAM policy s3:GetObject least privilege"),
        _chunk("C-2", SourceCategory.OWASP, "Broken Object Level Authorization on /api/v1/users"),
        _chunk("C-3", SourceCategory.NIST, "NIST CSF Govern and Protect functions"),
    ]
    bm25 = BM25KeywordSearch()
    bm25.build(chunks)
    bm25.save(tmp_path)

    reloaded = BM25KeywordSearch.load(tmp_path)
    hits = reloaded.search("s3:GetObject", top_k=2)
    assert len(hits) == 1
    assert hits[0][0].metadata.chunk_id == "C-1"

    filtered = reloaded.search(
        "s3:GetObject",
        top_k=2,
        filters=RetrievalFilters(source_category=SourceCategory.OWASP),
    )
    assert filtered == []
