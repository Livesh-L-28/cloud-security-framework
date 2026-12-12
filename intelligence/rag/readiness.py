"""Strict validation of provisioned retrieval artifacts."""

import hashlib
import os
from pathlib import Path

from intelligence.rag.embeddings import EmbeddingEngine
from intelligence.rag.indexing import (
    INDEX_ARTIFACTS,
    INDEX_VERSION,
    IndexingError,
    get_index_status,
    load_processed_chunks,
)
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.retriever import HybridRetriever


def validate_retrieval(warm: bool = False) -> dict:
    root = Path(os.getenv("AEGIS_INDEX_DIR", "knowledge_base/indexes"))
    processed = Path(os.getenv("AEGIS_PROCESSED_DIR", "knowledge_base/processed"))
    status = get_index_status(processed, root / "index_manifest.json")
    if status["status"] != "ready":
        raise IndexingError("Retrieval source manifest is missing or stale.")
    manifest = status["manifest"]
    if manifest.get("index_version") != INDEX_VERSION:
        raise IndexingError("Unsupported retrieval index version.")

    model = EmbeddingEngine()
    reranker = CrossEncoderReranker()
    if (manifest.get("embedding_model"), manifest.get("embedding_revision")) != (model.model_name, model.revision):
        raise IndexingError("Index embedding model or revision differs from the configured model.")
    hashes = manifest.get("artifact_hashes", {})
    for name in INDEX_ARTIFACTS:
        digest = hashlib.sha256((root / name).read_bytes()).hexdigest()
        if hashes.get(name) != digest:
            raise IndexingError(f"Retrieval artifact hash mismatch: {name}")

    chunks, _ = load_processed_chunks(processed)
    retriever = HybridRetriever.from_disk(root / "faiss", root / "bm25")
    index = retriever.vector_store.index
    if (
        index is None
        or index.d != manifest.get("embedding_dimension")
        or index.ntotal != manifest.get("chunk_count")
        or retriever.vector_store.chunks != chunks
        or retriever.keyword_search.chunks != chunks
    ):
        raise IndexingError("Index dimensions or indexed corpus do not match the manifest.")
    if warm:
        if model.dimension != index.d:
            raise IndexingError("Embedding model dimension differs from the FAISS dimension.")
        reranker._get_model()
    return {"index_version": INDEX_VERSION, "chunks": index.ntotal,
            "embedding_device": model.device, "reranker_device": reranker.device}


if __name__ == "__main__":
    print(validate_retrieval(warm=True))
