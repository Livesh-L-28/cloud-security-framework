"""Metadata models and stable ID generation for knowledge-base documents and chunks."""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class SourceCategory(str, Enum):
    """Supported knowledge-base source categories."""

    AWS = "AWS"
    OWASP = "OWASP"
    NIST = "NIST"


DEFAULT_THREAT_CATEGORIES: dict[SourceCategory, str] = {
    SourceCategory.AWS: "Cloud Misconfiguration",
    SourceCategory.OWASP: "API Threat",
    SourceCategory.NIST: "Security Governance",
}


def _slugify_token(value: str, max_len: int = 16) -> str:
    """Convert a string into a stable uppercase alphanumeric token."""
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", value.strip()).strip("-").upper()
    return (cleaned[:max_len] or "DOC").strip("-")


def generate_document_id(
    source_category: SourceCategory,
    topic: str | None,
    filename: str,
) -> str:
    """Generate a stable document ID from category, topic/filename, and a short hash."""
    prefix = source_category.value
    label = _slugify_token(topic or filename.rsplit(".", 1)[0], max_len=12)
    digest = hashlib.sha256(f"{prefix}:{filename}".encode()).hexdigest()[:6].upper()
    return f"{prefix}-{label}-{digest}"


def generate_chunk_id(document_id: str, chunk_index: int) -> str:
    """Generate a stable, zero-padded chunk ID from document_id and 1-based position."""
    if chunk_index < 1:
        raise ValueError("chunk_index must be >= 1")
    return f"{document_id}-{chunk_index:04d}"


class DocumentMetadata(BaseModel):
    """Document-level metadata preserved for source traceability."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    document_id: str = Field(..., min_length=1)
    source_category: SourceCategory
    document_title: str = Field(..., min_length=1)
    source_url: str | None = None
    filename: str = Field(..., min_length=1)
    topic: str | None = None
    threat_category: str = Field(..., min_length=1)
    content_type: str = Field(default="documentation", min_length=1)
    retrieval_date: str | None = Field(
        default_factory=lambda: datetime.now(UTC).strftime("%Y-%m-%d")
    )


class ChunkMetadata(BaseModel):
    """Chunk-level metadata attached to every processed knowledge-base chunk."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    chunk_id: str = Field(..., min_length=1)
    document_id: str = Field(..., min_length=1)
    source_category: SourceCategory
    document_title: str = Field(..., min_length=1)
    source_url: str | None = None
    filename: str = Field(..., min_length=1)
    section: str | None = None
    page_number: int | None = Field(default=None, ge=1)
    topic: str | None = None
    threat_category: str = Field(..., min_length=1)
    content_type: str = Field(default="documentation", min_length=1)
    chunk_index: int = Field(..., ge=1)
    char_count: int = Field(..., ge=1)


class ProcessedChunk(BaseModel):
    """A cleaned, validated text chunk with its full metadata."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1)
    metadata: ChunkMetadata
