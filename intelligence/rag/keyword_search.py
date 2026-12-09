"""BM25 keyword search engine preserving technical security identifiers."""

from __future__ import annotations

import re
from pathlib import Path

from rank_bm25 import BM25Okapi

from intelligence.rag.metadata import ProcessedChunk
from intelligence.rag.retrieval_models import RetrievalFilters

_TOKEN_RE = re.compile(r"[A-Za-z0-9_./:-]+")


def tokenize_technical_text(text: str) -> list[str]:
    """Tokenize text while preserving IAM actions, API paths, and config keys."""
    if not text:
        return []
    tokens = _TOKEN_RE.findall(text.lower())
    return [tok.rstrip(".:") for tok in tokens if tok.rstrip(".:")]


class BM25KeywordSearch:
    """Local BM25Okapi index over ProcessedChunk texts with metadata persistence."""

    def __init__(self) -> None:
        self.bm25: BM25Okapi | None = None
        self.chunks: list[ProcessedChunk] = []

    @property
    def size(self) -> int:
        """Return number of indexed chunks."""
        return len(self.chunks)

    def build(self, chunks: list[ProcessedChunk]) -> None:
        """Build BM25 index from validated ProcessedChunk objects."""
        if not chunks:
            raise ValueError("Cannot build BM25 index from empty chunk list.")

        tokenized_corpus = [tokenize_technical_text(c.text) for c in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)
        self.chunks = list(chunks)

    def search(
        self,
        query: str,
        top_k: int = 10,
        filters: RetrievalFilters | None = None,
    ) -> list[tuple[ProcessedChunk, int, float]]:
        """Search the BM25 index and return (chunk, 1-based rank, score) tuples."""
        if self.bm25 is None or not self.chunks:
            return []
        if top_k < 1:
            raise ValueError("top_k must be >= 1")

        query_tokens = tokenize_technical_text(query)
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)
        scored_indices = sorted(
            range(len(self.chunks)),
            key=lambda i: float(scores[i]),
            reverse=True,
        )

        results: list[tuple[ProcessedChunk, int, float]] = []
        rank = 0
        for idx in scored_indices:
            score = float(scores[idx])
            if score <= 0.0:
                continue
            chunk = self.chunks[idx]
            if filters is not None and not filters.matches(chunk.metadata):
                continue
            rank += 1
            results.append((chunk, rank, score))
            if rank >= top_k:
                break

        return results

    def save(self, directory: str | Path) -> None:
        """Persist BM25 corpus chunks so the index can be reloaded."""
        if self.bm25 is None:
            raise ValueError("No BM25 index to save.")
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)
        corpus_path = out_dir / "corpus_chunks.jsonl"
        with corpus_path.open("w", encoding="utf-8") as fh:
            for chunk in self.chunks:
                fh.write(chunk.model_dump_json() + "\n")

    @classmethod
    def load(cls, directory: str | Path) -> BM25KeywordSearch:
        """Reload BM25 index from persisted corpus chunks."""
        src_dir = Path(directory)
        corpus_path = src_dir / "corpus_chunks.jsonl"
        if not corpus_path.exists():
            raise FileNotFoundError(f"BM25 corpus file not found in '{src_dir}'.")

        chunks = [
            ProcessedChunk.model_validate_json(line)
            for line in corpus_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        instance = cls()
        if chunks:
            instance.build(chunks)
        return instance
