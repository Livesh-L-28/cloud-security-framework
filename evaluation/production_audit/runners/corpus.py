"""Reconcile the local documents, stored chunks, and both persisted indexes."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import faiss
import numpy as np

from intelligence.llm.grounded_service import _truncate_sentence_aware
from intelligence.rag.document_loader import load_document
from intelligence.rag.indexing import get_index_status, load_processed_chunks

AUDIT = Path(__file__).resolve().parents[1]
KB = Path("knowledge_base")


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def main():
    reachable = set(json.loads((AUDIT / "retrieval_results/source_checks.json").read_text())["urls"])
    manifest = json.loads((KB / "manifests/ingestion_manifest.json").read_text())
    processed, _ = load_processed_chunks(KB / "processed")
    faiss_rows = read_jsonl(KB / "indexes/faiss/metadata.jsonl")
    bm25_rows = read_jsonl(KB / "indexes/bm25/corpus_chunks.jsonl")
    index = faiss.read_index(str(KB / "indexes/faiss/index.faiss"))
    vectors = index.reconstruct_n(0, index.ntotal)
    processed_rows = [chunk.model_dump(mode="json") for chunk in processed]
    report = {
        "manifest": get_index_status(), "documents": [], "chunks": [],
        "indexes": {"faiss_type": type(index).__name__, "metric_type": index.metric_type,
                    "dimension": index.d, "vectors": index.ntotal,
                    "duplicate_vectors": len(vectors) - len({vector.tobytes() for vector in vectors}),
                    "norm_min": float(np.linalg.norm(vectors, axis=1).min()),
                    "norm_max": float(np.linalg.norm(vectors, axis=1).max()),
                    "faiss_exact_mapping": faiss_rows == processed_rows,
                    "bm25_exact_mapping": bm25_rows == processed_rows},
    }
    hashes = Counter()
    for identifier, item in manifest["documents"].items():
        file = KB / item["source_category"].lower() / item["filename"]
        raw = file.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        hashes[sha] += 1
        parsed = load_document(file)
        selected = [chunk for chunk in processed if chunk.metadata.document_id == identifier]
        report["documents"].append({
            **item, "path": str(file), "sha256": sha, "bytes": len(raw), "type": "HTML",
            "parsed_sections": len(parsed.sections), "observed_chunks": len(selected),
            "publication_date": None, "retrieval_date": None, "page_count": None,
            "publisher": {"AWS":"Amazon Web Services","NIST":"NIST","OWASP":"OWASP"}[item["source_category"]],
            "version": {"AWS":"unversioned local HTML","NIST":"CSF 2.0 landing page",
                        "OWASP":"2023 and 2019 landing page navigation"}[item["source_category"]],
            "source_url_reachable": item["source_url"] in reachable,
        })
    for row in report["documents"]:
        row["duplicate_exact_bytes"] = hashes[row["sha256"]] > 1
    text_counts = Counter(re.sub(r"\s+", " ", item.text).strip() for item in processed)
    for chunk in processed:
        sent = _truncate_sentence_aware(chunk.text, 1000)
        report["chunks"].append({
            **chunk.metadata.model_dump(mode="json"),
            "stored_chars": len(chunk.text), "context_chars": len(sent),
            "approx_words": len(chunk.text.split()),
            "exact_text_duplicate": text_counts[re.sub(r"\s+", " ", chunk.text).strip()] > 1,
            "tail_chars_omitted": len(chunk.text) - len(sent.rstrip(".")) if sent != chunk.text else 0,
            "instruction_like_marker": bool(re.search(
                r"ignore (?:previous|all) instructions|system prompt|override verification",
                chunk.text, re.I)),
            "start": chunk.text[:180],
        })
    (AUDIT / "retrieval_results/corpus.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
