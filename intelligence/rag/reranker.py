"""Cross-encoder reranker for second-stage Hybrid RAG candidate scoring.

Default model: cross-encoder/ms-marco-MiniLM-L-6-v2.
"""

from __future__ import annotations

import os

from intelligence.rag.retrieval_models import RerankedResultItem, RetrievalResultItem


class RerankerModelError(Exception):
    """Raised when the cross-encoder model fails to initialize or score."""


class CrossEncoderReranker:
    """Lazy-loaded CrossEncoder wrapper for reranking HybridRetriever candidates."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or os.getenv(
            "RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )
        self._model = None

    def _get_model(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder

                self._model = CrossEncoder(self.model_name)
            except Exception as exc:
                raise RerankerModelError(
                    f"Failed to load cross-encoder model '{self.model_name}': {exc}"
                ) from exc
        return self._model

    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResultItem],
        top_k: int = 5,
    ) -> list[RerankedResultItem]:
        """Score (query, candidate.content) pairs and return top_k sorted by rerank_score."""
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")
        if top_k < 1:
            raise ValueError("top_k must be >= 1")
        if not candidates:
            return []

        model = self._get_model()
        pairs = [(query.strip(), item.content) for item in candidates]
        try:
            scores = model.predict(pairs)
        except Exception as exc:
            raise RerankerModelError(f"Cross-encoder scoring failed: {exc}") from exc

        scored: list[RerankedResultItem] = []
        for item, score in zip(candidates, scores, strict=True):
            scored.append(
                RerankedResultItem(
                    **item.model_dump(),
                    rerank_score=float(score),
                )
            )

        scored.sort(key=lambda x: (-x.rerank_score, x.chunk_id))
        return scored[:top_k]
