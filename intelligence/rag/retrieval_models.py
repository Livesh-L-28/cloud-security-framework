"""Pydantic models for Hybrid RAG retrieval filters and results."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from intelligence.rag.metadata import ChunkMetadata, SourceCategory


class RetrievalFilters(BaseModel):
    """Optional metadata filters applied consistently across dense and BM25 search."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_category: SourceCategory | None = None
    topic: str | None = None
    threat_category: str | None = None
    document_id: str | None = None
    content_type: str | None = None

    def matches(self, metadata: ChunkMetadata) -> bool:
        """Return True if the chunk metadata satisfies all non-null filters."""
        if self.source_category is not None and metadata.source_category != self.source_category:
            return False
        if self.topic is not None and metadata.topic != self.topic:
            return False
        if self.threat_category is not None and metadata.threat_category != self.threat_category:
            return False
        if self.document_id is not None and metadata.document_id != self.document_id:
            return False
        return not (
            self.content_type is not None and metadata.content_type != self.content_type
        )


class RetrievalResultItem(BaseModel):
    """Single traceable retrieval result returned by the Hybrid Retriever."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    document_id: str
    content: str
    source_category: SourceCategory
    document_title: str
    source_url: str | None = None
    section: str | None = None
    page_number: int | None = None
    dense_rank: int | None = None
    dense_score: float | None = None
    bm25_rank: int | None = None
    bm25_score: float | None = None
    rrf_score: float


class RetrievalResponse(BaseModel):
    """Typed response from HybridRetriever.retrieve()."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1)
    filters: RetrievalFilters | None = None
    total_results: int = Field(..., ge=0)
    results: list[RetrievalResultItem] = Field(default_factory=list)


class RerankedResultItem(RetrievalResultItem):
    """Retrieval result enriched with second-stage cross-encoder score."""

    rerank_score: float


class RerankedRetrievalResponse(BaseModel):
    """Typed response after second-stage cross-encoder reranking."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1)
    filters: RetrievalFilters | None = None
    total_candidates: int = Field(..., ge=0)
    total_results: int = Field(..., ge=0)
    results: list[RerankedResultItem] = Field(default_factory=list)
