"""Unit tests for indexing.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from intelligence.rag.indexing import IndexingError, build_indexes, get_index_status
from intelligence.rag.metadata import ChunkMetadata, ProcessedChunk, SourceCategory


def _write_chunk(path: Path, cid: str, text: str) -> None:
    chunk = ProcessedChunk(
        text=text,
        metadata=ChunkMetadata(
            chunk_id=cid,
            document_id="DOC-1",
            source_category=SourceCategory.AWS,
            document_title="AWS S3",
            source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
            filename="s3.html",
            threat_category="Cloud Misconfiguration",
            chunk_index=1,
            char_count=len(text),
        ),
    )
    path.write_text(chunk.model_dump_json() + "\n", encoding="utf-8")


def test_build_indexes_and_stale_detection(tmp_path: Path) -> None:
    """Indexing should build FAISS + BM25, write manifest, and detect stale data."""
    proc_dir = tmp_path / "processed"
    proc_dir.mkdir()
    jsonl = proc_dir / "aws_chunks.jsonl"
    _write_chunk(jsonl, "AWS-1", "S3 Block Public Access")

    mock_engine = MagicMock()
    mock_engine.model_name = "mock-minilm"
    mock_engine.revision = None
    mock_engine.encode_texts.return_value = np.array([[1.0, 0.0]], dtype=np.float32)

    manifest_path = tmp_path / "indexes" / "index_manifest.json"
    manifest = build_indexes(
        processed_dir=proc_dir,
        faiss_dir=tmp_path / "indexes" / "faiss",
        bm25_dir=tmp_path / "indexes" / "bm25",
        manifest_path=manifest_path,
        engine=mock_engine,
    )
    assert manifest["chunk_count"] == 1
    assert get_index_status(proc_dir, manifest_path)["stale"] is False

    _write_chunk(jsonl, "AWS-2", "Updated S3 content")
    assert get_index_status(proc_dir, manifest_path)["stale"] is True


def test_indexing_rejects_duplicate_chunk_ids(tmp_path: Path) -> None:
    """Duplicate chunk_ids across processed JSONL files should raise IndexingError."""
    proc_dir = tmp_path / "processed"
    proc_dir.mkdir()
    c1 = ProcessedChunk(
        text="A",
        metadata=ChunkMetadata(
            chunk_id="DUP-1",
            document_id="D1",
            source_category=SourceCategory.AWS,
            document_title="Doc",
            filename="a.html",
            threat_category="Cloud Misconfiguration",
            chunk_index=1,
            char_count=1,
        ),
    )
    (proc_dir / "aws_chunks.jsonl").write_text(
        c1.model_dump_json() + "\n" + c1.model_dump_json() + "\n",
        encoding="utf-8",
    )

    with pytest.raises(IndexingError, match="Duplicate chunk_id"):
        build_indexes(processed_dir=proc_dir, engine=MagicMock())
