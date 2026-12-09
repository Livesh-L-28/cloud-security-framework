"""Hybrid RAG retriever combining FAISS dense search, BM25, and RRF."""

from __future__ import annotations

from pathlib import Path

from intelligence.rag.embeddings import EmbeddingEngine
from intelligence.rag.fusion import reciprocal_rank_fusion
from intelligence.rag.keyword_search import BM25KeywordSearch
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retrieval_models import (
    RerankedRetrievalResponse,
    RetrievalFilters,
    RetrievalResponse,
)
from intelligence.rag.vector_store import FaissVectorStore


class HybridRetriever:
    """Orchestrates query encoding, dense + BM25 search, filtering, and RRF fusion."""

    def __init__(
        self,
        embedding_engine: EmbeddingEngine,
        vector_store: FaissVectorStore,
        keyword_search: BM25KeywordSearch,
        rrf_k: int = 60,
    ) -> None:
        self.embedding_engine = embedding_engine
        self.vector_store = vector_store
        self.keyword_search = keyword_search
        self.rrf_k = rrf_k

    @classmethod
    def from_disk(
        cls,
        faiss_dir: str | Path = "knowledge_base/indexes/faiss",
        bm25_dir: str | Path = "knowledge_base/indexes/bm25",
        model_name: str | None = None,
        rrf_k: int = 60,
    ) -> HybridRetriever:
        """Load persisted FAISS and BM25 indexes from disk."""
        engine = EmbeddingEngine(model_name=model_name)
        vector_store = FaissVectorStore.load(faiss_dir)
        keyword_search = BM25KeywordSearch.load(bm25_dir)
        return cls(
            embedding_engine=engine,
            vector_store=vector_store,
            keyword_search=keyword_search,
            rrf_k=rrf_k,
        )

    def retrieve(
        self,
        query: str,
        top_k: int = 10,
        filters: RetrievalFilters | dict | None = None,
    ) -> RetrievalResponse:
        """Run hybrid retrieval and return a traceable RetrievalResponse."""
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")
        if top_k < 1:
            raise ValueError("top_k must be >= 1")

        parsed_filters: RetrievalFilters | None = None
        if isinstance(filters, dict):
            parsed_filters = RetrievalFilters.model_validate(filters)
        elif isinstance(filters, RetrievalFilters):
            parsed_filters = filters

        query_vec = self.embedding_engine.encode_query(query.strip())
        candidate_k = max(top_k * 2, 20)

        dense_results = self.vector_store.search(
            query_vector=query_vec,
            top_k=candidate_k,
            filters=parsed_filters,
        )
        bm25_results = self.keyword_search.search(
            query=query.strip(),
            top_k=candidate_k,
            filters=parsed_filters,
        )

        fused = reciprocal_rank_fusion(
            dense_results=dense_results,
            bm25_results=bm25_results,
            k=self.rrf_k,
            top_k=top_k,
        )

        return RetrievalResponse(
            query=query.strip(),
            filters=parsed_filters,
            total_results=len(fused),
            results=fused,
        )


def retrieve(
    query: str,
    top_k: int = 10,
    filters: RetrievalFilters | dict | None = None,
) -> RetrievalResponse:
    """Convenience function to query the default persisted Hybrid RAG indexes."""
    retriever = HybridRetriever.from_disk()
    return retriever.retrieve(query=query, top_k=top_k, filters=filters)


def retrieve_and_rerank(
    query: str,
    candidate_k: int = 10,
    top_k: int = 5,
    filters: RetrievalFilters | dict | None = None,
    retriever: HybridRetriever | None = None,
    reranker: CrossEncoderReranker | None = None,
) -> RerankedRetrievalResponse:
    """Run two-stage retrieval: HybridRetriever (candidate_k) -> CrossEncoderReranker (top_k)."""
    active_retriever = retriever or HybridRetriever.from_disk()
    active_reranker = reranker or CrossEncoderReranker()

    hybrid_resp = active_retriever.retrieve(query=query, top_k=candidate_k, filters=filters)
    reranked = active_reranker.rerank(query=query, candidates=hybrid_resp.results, top_k=top_k)

    return RerankedRetrievalResponse(
        query=hybrid_resp.query,
        filters=hybrid_resp.filters,
        total_candidates=hybrid_resp.total_results,
        total_results=len(reranked),
        results=reranked,
    )
