"""Hybrid RAG retriever combining FAISS dense search, BM25, and RRF."""

from __future__ import annotations

import os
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
        faiss_dir: str | Path | None = None,
        bm25_dir: str | Path | None = None,
        model_name: str | None = None,
        rrf_k: int = 60,
    ) -> HybridRetriever:
        """Load persisted FAISS and BM25 indexes from disk."""
        engine = EmbeddingEngine(model_name=model_name)
        root = Path(os.getenv("AEGIS_INDEX_DIR", "knowledge_base/indexes"))
        vector_store = FaissVectorStore.load(faiss_dir or root / "faiss")
        keyword_search = BM25KeywordSearch.load(bm25_dir or root / "bm25")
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
        strategy: str = "hybrid_rrf",
    ) -> RetrievalResponse:
        """Run configurable retrieval ('faiss', 'bm25', 'hybrid_rrf') and return RetrievalResponse."""
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")
        if top_k < 1:
            raise ValueError("top_k must be >= 1")
        if strategy not in {"faiss", "bm25", "hybrid_rrf"}:
            raise ValueError(f"Unsupported retrieval strategy: '{strategy}'")

        parsed_filters: RetrievalFilters | None = None
        if isinstance(filters, dict):
            parsed_filters = RetrievalFilters.model_validate(filters)
        elif isinstance(filters, RetrievalFilters):
            parsed_filters = filters

        candidate_k = max(top_k * 2, 20)
        dense_results = []
        bm25_results = []

        if strategy in {"faiss", "hybrid_rrf"}:
            query_vec = self.embedding_engine.encode_query(query.strip())
            dense_results = self.vector_store.search(
                query_vector=query_vec,
                top_k=candidate_k,
                filters=parsed_filters,
            )

        if strategy in {"bm25", "hybrid_rrf"}:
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


def retrieve_chunks_by_ids(chunk_ids: list[str]) -> list[RerankedResultItem]:
    """Resolve authoritative knowledge chunks directly by stable chunk_id from active AEGIS_INDEX_DIR."""
    if not chunk_ids:
        return []
    import json
    from intelligence.rag.retrieval_models import RerankedResultItem
    root = Path(os.getenv("AEGIS_INDEX_DIR", "knowledge_base/indexes"))
    meta_path = root / "faiss" / "metadata.jsonl"
    if not meta_path.exists():
        meta_path = root / "bm25" / "corpus_chunks.jsonl"
    if not meta_path.exists():
        return []
    wanted = set(chunk_ids)
    found: dict[str, RerankedResultItem] = {}
    with meta_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rec = json.loads(line)
            meta = rec.get("metadata", rec)
            cid = meta.get("chunk_id")
            if cid in wanted and cid not in found:
                found[cid] = RerankedResultItem(
                    chunk_id=cid,
                    document_id=meta["document_id"],
                    document_title=meta["document_title"],
                    source_category=meta["source_category"],
                    source_url=meta.get("source_url"),
                    section=meta.get("section"),
                    page_number=meta.get("page_number"),
                    content=rec["text"],
                    rrf_score=1.0,
                    rerank_score=1.0,
                )
    return [found[cid] for cid in chunk_ids if cid in found]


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

def retrieve_chunks_by_ids(chunk_ids: list[str]) -> list[RerankedResultItem]:
    """Resolve authoritative knowledge chunks directly by stable chunk_id from active AEGIS_INDEX_DIR."""
    if not chunk_ids:
        return []
    import json
    from intelligence.rag.retrieval_models import RerankedResultItem
    root = Path(os.getenv("AEGIS_INDEX_DIR", "knowledge_base/indexes"))
    meta_path = root / "faiss" / "metadata.jsonl"
    if not meta_path.exists():
        meta_path = root / "bm25" / "corpus_chunks.jsonl"
    if not meta_path.exists():
        return []
    wanted = set(chunk_ids)
    found: dict[str, RerankedResultItem] = {}
    with meta_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rec = json.loads(line)
            meta = rec.get("metadata", rec)
            cid = meta.get("chunk_id")
            if cid in wanted and cid not in found:
                found[cid] = RerankedResultItem(
                    chunk_id=cid,
                    document_id=meta["document_id"],
                    document_title=meta["document_title"],
                    source_category=meta["source_category"],
                    source_url=meta.get("source_url"),
                    section=meta.get("section"),
                    page_number=meta.get("page_number"),
                    content=rec["text"],
                    rrf_score=1.0,
                    rerank_score=1.0,
                )
    return [found[cid] for cid in chunk_ids if cid in found]


