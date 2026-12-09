"""Unit tests for metadata.py."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from intelligence.rag.metadata import (
    ChunkMetadata,
    SourceCategory,
    generate_chunk_id,
    generate_document_id,
)


def test_stable_id_generation() -> None:
    """Document and chunk IDs should be deterministic."""
    doc_id_1 = generate_document_id(SourceCategory.AWS, "S3", "s3-security.pdf")
    doc_id_2 = generate_document_id(SourceCategory.AWS, "S3", "s3-security.pdf")
    assert doc_id_1 == doc_id_2
    assert doc_id_1.startswith("AWS-S3-")
    assert generate_chunk_id(doc_id_1, 1) == f"{doc_id_1}-0001"


def test_metadata_validation_and_missing_required_fields() -> None:
    """ChunkMetadata should allow null optional fields and reject missing required ones."""
    valid = ChunkMetadata(
        chunk_id="OWASP-API-0001",
        document_id="OWASP-API-123456",
        source_category=SourceCategory.OWASP,
        document_title="OWASP API Security Top 10",
        source_url=None,
        filename="api-top-10.html",
        section=None,
        page_number=None,
        topic=None,
        threat_category="API Threat",
        chunk_index=1,
        char_count=42,
    )
    assert valid.page_number is None
    assert valid.section is None

    with pytest.raises(ValidationError):
        ChunkMetadata(chunk_id="ONLY-ID")  # type: ignore[call-arg]
