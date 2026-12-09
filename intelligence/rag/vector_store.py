"""FAISS dense vector store with explicit metadata mapping and persistence."""

from __future__ import annotations

from pathlib import Path

import faiss
import numpy as np

from intelligence.rag.metadata import ProcessedChunk
from intelligence.rag.retrieval_models import RetrievalFilters


class VectorStoreError(Exception):
    """Raised when FAISS index operations or validation fail."""


class FaissVectorStore:
    """Local FAISS IndexFlatIP store with explicit chunk metadata mapping."""

    def __init__(self) -> None:
        self.index: faiss.IndexFlatIP | None = None
        self.chunks: list[ProcessedChunk] = []

    @property
    def size(self) -> int:
        """Return number of indexed chunks."""
        return len(self.chunks)

    def build(self, chunks: list[ProcessedChunk], embeddings: np.ndarray) -> None:
        """Build a new FAISS IndexFlatIP from chunks and L2-normalized embeddings."""
        if not chunks:
            raise VectorStoreError("Cannot build FAISS index from empty chunk list.")
        if embeddings.ndim != 2 or embeddings.shape[0] != len(chunks):
            raise VectorStoreError(
                f"Embeddings shape {embeddings.shape} does not match {len(chunks)} chunks."
            )

        seen_ids: set[str] = set()
        for chunk in chunks:
            cid = chunk.metadata.chunk_id
            if cid in seen_ids:
                raise VectorStoreError(f"Duplicate chunk_id detected: '{cid}'.")
            seen_ids.add(cid)

        dim = int(embeddings.shape[1])
        index = faiss.IndexFlatIP(dim)
        index.add(np.ascontiguousarray(embeddings, dtype=np.float32))

        self.index = index
        self.chunks = list(chunks)

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 10,
        filters: RetrievalFilters | None = None,
    ) -> list[tuple[ProcessedChunk, int, float]]:
        """Search the FAISS index and return (chunk, 1-based rank, score) tuples."""
        if self.index is None or self.index.ntotal == 0:
            return []
        if top_k < 1:
            raise ValueError("top_k must be >= 1")

        vec = np.asarray(query_vector, dtype=np.float32)
        if vec.ndim == 1:
            vec = vec.reshape(1, -1)

        search_k = self.index.ntotal if filters is not None else min(top_k, self.index.ntotal)
        scores, indices = self.index.search(np.ascontiguousarray(vec), search_k)

        results: list[tuple[ProcessedChunk, int, float]] = []
        rank = 0
        for idx, score in zip(indices[0], scores[0], strict=True):
            if idx < 0 or idx >= len(self.chunks):
                continue
            chunk = self.chunks[int(idx)]
            if filters is not None and not filters.matches(chunk.metadata):
                continue
            rank += 1
            results.append((chunk, rank, float(score)))
            if rank >= top_k:
                break

        return results

    def save(self, directory: str | Path) -> None:
        """Persist the FAISS index and chunk metadata locally."""
        if self.index is None:
            raise VectorStoreError("No FAISS index to save.")

        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)

        faiss.write_index(self.index, str(out_dir / "index.faiss"))
        meta_path = out_dir / "metadata.jsonl"
        with meta_path.open("w", encoding="utf-8") as fh:
            for chunk in self.chunks:
                fh.write(chunk.model_dump_json() + "\n")

    @classmethod
    def load(cls, directory: str | Path) -> FaissVectorStore:
        """Load a persisted FAISS index and validate metadata consistency."""
        src_dir = Path(directory)
        index_path = src_dir / "index.faiss"
        meta_path = src_dir / "metadata.jsonl"

        if not index_path.exists() or not meta_path.exists():
            raise VectorStoreError(f"FAISS index or metadata missing in '{src_dir}'.")

        index = faiss.read_index(str(index_path))
        chunks: list[ProcessedChunk] = []
        for line in meta_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                chunks.append(ProcessedChunk.model_validate_json(line))

        if index.ntotal != len(chunks):
            raise VectorStoreError(
                f"Index size ({index.ntotal}) does not match metadata count ({len(chunks)})."
            )

        store = cls()
        store.index = index
        store.chunks = chunks
        return store
