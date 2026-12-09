"""Unit tests for chunking.py."""

from __future__ import annotations

from intelligence.rag.chunking import chunk_sections
from intelligence.rag.document_loader import DocumentSection
from intelligence.rag.metadata import DocumentMetadata, SourceCategory


def _sample_doc_meta() -> DocumentMetadata:
    return DocumentMetadata(
        document_id="AWS-S3-ABC123",
        source_category=SourceCategory.AWS,
        document_title="Amazon S3 Security",
        source_url="https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
        filename="s3-security.md",
        topic="S3",
        threat_category="Cloud Misconfiguration",
    )


def test_chunk_size_and_overlap() -> None:
    """Long sections should split into overlapping chunks with unique stable IDs."""
    sentences = [f"Sentence {i} describes AWS S3 bucket policy controls." for i in range(1, 35)]
    sections = [DocumentSection(text=" ".join(sentences), section="Bucket Policies", page_number=2)]
    chunks = chunk_sections(sections, _sample_doc_meta(), target_tokens=60, overlap_tokens=15)

    assert len(chunks) > 1
    assert chunks[0].metadata.chunk_id == "AWS-S3-ABC123-0001"
    assert chunks[1].metadata.chunk_id == "AWS-S3-ABC123-0002"
    assert chunks[0].metadata.section == "Bucket Policies"
    assert chunks[0].metadata.page_number == 2
    assert len({c.text for c in chunks}) == len(chunks)


def test_chunk_short_and_empty_sections() -> None:
    """Short sections produce one chunk; empty sections produce none."""
    meta = _sample_doc_meta()
    assert chunk_sections([DocumentSection(text="   ")], meta) == []

    short = chunk_sections([DocumentSection(text="Enable Block Public Access.")], meta)
    assert len(short) == 1
    assert short[0].metadata.chunk_id == "AWS-S3-ABC123-0001"
