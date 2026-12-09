"""Sentence-aware text chunking with configurable token approximation and overlap."""

from __future__ import annotations

import re

from intelligence.rag.document_loader import DocumentSection
from intelligence.rag.metadata import (
    ChunkMetadata,
    DocumentMetadata,
    ProcessedChunk,
    generate_chunk_id,
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`\"'(\[])")


def estimate_tokens(text: str) -> int:
    """Approximate token count using whitespace-delimited word count."""
    return len(text.split())


def _split_into_sentences(text: str) -> list[str]:
    """Split text into sentence-like units while preserving paragraph structure."""
    units: list[str] = []
    for paragraph in text.split("\n\n"):
        para = paragraph.strip()
        if not para:
            continue
        sentences = _SENTENCE_SPLIT_RE.split(para)
        for sent in sentences:
            cleaned = sent.strip()
            if cleaned:
                units.append(cleaned)
    return units


def chunk_sections(
    sections: list[DocumentSection],
    doc_meta: DocumentMetadata,
    target_tokens: int = 600,
    overlap_tokens: int = 90,
) -> list[ProcessedChunk]:
    """Split cleaned document sections into overlapping, metadata-rich chunks.

    Note: Uses whitespace word count as a lightweight token approximation.
    """
    if target_tokens < 1:
        raise ValueError("target_tokens must be >= 1")
    if overlap_tokens < 0 or overlap_tokens >= target_tokens:
        raise ValueError("overlap_tokens must be >= 0 and < target_tokens")

    chunks: list[ProcessedChunk] = []
    chunk_index = 0
    seen_texts: set[str] = set()

    for sec in sections:
        sentences = _split_into_sentences(sec.text)
        if not sentences:
            continue

        current_units: list[str] = []
        current_tokens = 0

        for unit in sentences:
            unit_tokens = estimate_tokens(unit)
            if current_units and current_tokens + unit_tokens > target_tokens:
                chunk_text = " ".join(current_units).strip()
                if chunk_text and chunk_text not in seen_texts:
                    chunk_index += 1
                    seen_texts.add(chunk_text)
                    chunks.append(
                        ProcessedChunk(
                            text=chunk_text,
                            metadata=ChunkMetadata(
                                chunk_id=generate_chunk_id(doc_meta.document_id, chunk_index),
                                document_id=doc_meta.document_id,
                                source_category=doc_meta.source_category,
                                document_title=doc_meta.document_title,
                                source_url=doc_meta.source_url,
                                filename=doc_meta.filename,
                                section=sec.section,
                                page_number=sec.page_number,
                                topic=doc_meta.topic,
                                threat_category=doc_meta.threat_category,
                                content_type=doc_meta.content_type,
                                chunk_index=chunk_index,
                                char_count=len(chunk_text),
                            ),
                        )
                    )

                overlap_units: list[str] = []
                overlap_count = 0
                for prev in reversed(current_units):
                    prev_tokens = estimate_tokens(prev)
                    if overlap_count + prev_tokens > overlap_tokens:
                        break
                    overlap_units.insert(0, prev)
                    overlap_count += prev_tokens

                current_units = overlap_units
                current_tokens = overlap_count

            current_units.append(unit)
            current_tokens += unit_tokens

        if current_units:
            chunk_text = " ".join(current_units).strip()
            if chunk_text and chunk_text not in seen_texts:
                chunk_index += 1
                seen_texts.add(chunk_text)
                chunks.append(
                    ProcessedChunk(
                        text=chunk_text,
                        metadata=ChunkMetadata(
                            chunk_id=generate_chunk_id(doc_meta.document_id, chunk_index),
                            document_id=doc_meta.document_id,
                            source_category=doc_meta.source_category,
                            document_title=doc_meta.document_title,
                            source_url=doc_meta.source_url,
                            filename=doc_meta.filename,
                            section=sec.section,
                            page_number=sec.page_number,
                            topic=doc_meta.topic,
                            threat_category=doc_meta.threat_category,
                            content_type=doc_meta.content_type,
                            chunk_index=chunk_index,
                            char_count=len(chunk_text),
                        ),
                    )
                )

    return chunks
