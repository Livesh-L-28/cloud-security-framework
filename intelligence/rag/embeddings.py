"""Local Sentence-Transformers embedding engine with L2 normalization.

Default model: sentence-transformers/all-MiniLM-L6-v2 (384 dimensions).
Similarity metric: Cosine similarity via L2-normalized vectors + inner product.
"""

from __future__ import annotations

import os
from functools import lru_cache

import numpy as np

from intelligence.rag.runtime import MODEL_LOCK, configured_device, validate_device


@lru_cache(maxsize=2)
def _load_model(model_name: str, device: str, revision: str | None):
    from sentence_transformers import SentenceTransformer

    validate_device(device)
    return SentenceTransformer(model_name, device=device, revision=revision)


class EmbeddingModelError(Exception):
    """Raised when the embedding model fails to initialize or encode."""


class EmbeddingEngine:
    """Wrapper around SentenceTransformer with lazy caching and L2 normalization."""

    _lock = MODEL_LOCK

    def __init__(self, model_name: str | None = None, device: str | None = None) -> None:
        self.model_name = model_name or os.getenv(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.device = configured_device("EMBEDDING_DEVICE", device)
        self.revision = os.getenv("EMBEDDING_REVISION") or (
            "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
            if self.model_name == "sentence-transformers/all-MiniLM-L6-v2" else None
        )
        self._model = None

    def _get_model(self):
        if self._model is None:
            try:
                with self._lock:
                    self._model = _load_model(self.model_name, self.device, self.revision)
            except Exception as exc:
                raise EmbeddingModelError(
                    f"Failed to load embedding model '{self.model_name}': {exc}"
                ) from exc
        return self._model

    @property
    def dimension(self) -> int:
        """Return embedding vector dimension."""
        model = self._get_model()
        dim = model.get_sentence_embedding_dimension()
        if dim is None:
            raise EmbeddingModelError("Could not determine embedding dimension.")
        return int(dim)

    def encode_texts(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Encode a list of texts into L2-normalized float32 embeddings."""
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        cleaned = [t.strip() for t in texts]
        if any(not t for t in cleaned):
            raise ValueError("Cannot encode empty text strings.")

        with self._lock:
            model = self._get_model()
            vectors = model.encode(
                cleaned,
                batch_size=batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )
        return np.asarray(vectors, dtype=np.float32)

    def encode_query(self, query: str) -> np.ndarray:
        """Encode a single query string into a 1D L2-normalized float32 vector."""
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")
        vectors = self.encode_texts([query.strip()])
        return vectors[0]


if __name__ == "__main__":
    engine = EmbeddingEngine()
    vec = engine.encode_query("How can an S3 bucket become publicly accessible?")
    print(f"Model: {engine.model_name} | Shape: {vec.shape} | Norm: {np.linalg.norm(vec):.4f}")
