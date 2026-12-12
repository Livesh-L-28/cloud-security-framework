"""Indexing pipeline for building, rebuilding, and inspecting Hybrid RAG indexes."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from intelligence.rag.embeddings import EmbeddingEngine
from intelligence.rag.keyword_search import BM25KeywordSearch
from intelligence.rag.metadata import ProcessedChunk
from intelligence.rag.vector_store import FaissVectorStore

INDEX_VERSION = "1.0.0"

INDEX_ARTIFACTS = ("faiss/index.faiss", "faiss/metadata.jsonl", "bm25/corpus_chunks.jsonl")


class IndexingError(Exception):
    """Raised when indexing fails due to missing, duplicate, or invalid data."""


def _compute_source_hash(jsonl_files: list[Path]) -> str:
    hasher = hashlib.sha256()
    for path in sorted(jsonl_files):
        hasher.update(path.name.encode("utf-8"))
        hasher.update(path.read_bytes())
    return hasher.hexdigest()


def load_processed_chunks(processed_dir: str | Path) -> tuple[list[ProcessedChunk], list[Path]]:
    """Load and validate all ProcessedChunk records from processed JSONL files."""
    proc_path = Path(processed_dir)
    if not proc_path.exists():
        raise IndexingError(f"Processed directory not found: {proc_path}")

    jsonl_files = sorted(proc_path.glob("*_chunks.jsonl"))
    if not jsonl_files:
        raise IndexingError(f"No *_chunks.jsonl files found in '{proc_path}'.")

    chunks: list[ProcessedChunk] = []
    seen_ids: set[str] = set()

    for file_path in jsonl_files:
        for line in file_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            chunk = ProcessedChunk.model_validate_json(line)
            cid = chunk.metadata.chunk_id
            if cid in seen_ids:
                raise IndexingError(f"Duplicate chunk_id '{cid}' found in '{file_path.name}'.")
            seen_ids.add(cid)
            chunks.append(chunk)

    if not chunks:
        raise IndexingError("No chunks found across processed JSONL files.")

    return chunks, jsonl_files


def build_indexes(
    processed_dir: str | Path = "knowledge_base/processed",
    faiss_dir: str | Path = "knowledge_base/indexes/faiss",
    bm25_dir: str | Path = "knowledge_base/indexes/bm25",
    manifest_path: str | Path = "knowledge_base/indexes/index_manifest.json",
    model_name: str | None = None,
    engine: EmbeddingEngine | None = None,
) -> dict[str, Any]:
    """Build and persist FAISS and BM25 indexes from processed JSONL chunks."""
    chunks, jsonl_files = load_processed_chunks(processed_dir)
    source_hash = _compute_source_hash(jsonl_files)

    emb_engine = engine or EmbeddingEngine(model_name=model_name)
    embeddings = emb_engine.encode_texts([c.text for c in chunks])

    vector_store = FaissVectorStore()
    vector_store.build(chunks, embeddings)
    vector_store.save(faiss_dir)

    keyword_search = BM25KeywordSearch()
    keyword_search.build(chunks)
    keyword_search.save(bm25_dir)

    manifest = {
        "index_version": INDEX_VERSION,
        "embedding_model": emb_engine.model_name,
        "embedding_revision": getattr(emb_engine, "revision", None),
        "embedding_dimension": embeddings.shape[1],
        "artifact_hashes": {
            name: hashlib.sha256(({ "faiss": Path(faiss_dir), "bm25": Path(bm25_dir) }[name.split("/")[0]]
                                  / name.split("/")[1]).read_bytes()).hexdigest()
            for name in INDEX_ARTIFACTS
        },
        "chunk_count": len(chunks),
        "source_files": [p.name for p in jsonl_files],
        "source_hash": source_hash,
        "built_at": datetime.now(UTC).isoformat(),
    }
    manifest_file = Path(manifest_path)
    manifest_file.parent.mkdir(parents=True, exist_ok=True)
    manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def get_index_status(
    processed_dir: str | Path = "knowledge_base/processed",
    manifest_path: str | Path = "knowledge_base/indexes/index_manifest.json",
) -> dict[str, Any]:
    """Inspect index manifest and detect whether indexes are missing or stale."""
    manifest_file = Path(manifest_path)
    if not manifest_file.exists():
        return {"status": "missing", "stale": True, "manifest": None}

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    proc_path = Path(processed_dir)
    jsonl_files = sorted(proc_path.glob("*_chunks.jsonl")) if proc_path.exists() else []
    current_hash = _compute_source_hash(jsonl_files) if jsonl_files else None
    is_stale = current_hash != manifest.get("source_hash")

    return {
        "status": "stale" if is_stale else "ready",
        "stale": is_stale,
        "manifest": manifest,
    }


def main() -> None:
    """CLI entry point for building, rebuilding, and inspecting Hybrid RAG indexes."""
    parser = argparse.ArgumentParser(description="Manage Hybrid RAG indexes.")
    parser.add_argument("action", choices=["build", "rebuild", "status"], help="Action to run.")
    parser.add_argument("--processed-dir", default="knowledge_base/processed")
    parser.add_argument("--faiss-dir", default="knowledge_base/indexes/faiss")
    parser.add_argument("--bm25-dir", default="knowledge_base/indexes/bm25")
    parser.add_argument("--manifest", default="knowledge_base/indexes/index_manifest.json")
    args = parser.parse_args()

    if args.action in {"build", "rebuild"}:
        result = build_indexes(
            processed_dir=args.processed_dir,
            faiss_dir=args.faiss_dir,
            bm25_dir=args.bm25_dir,
            manifest_path=args.manifest,
        )
    else:
        result = get_index_status(
            processed_dir=args.processed_dir,
            manifest_path=args.manifest,
        )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
