"""Compare the persisted index against a local rebuild using cached weights."""
import json
from pathlib import Path
import tempfile

import faiss
import numpy as np

from intelligence.rag.indexing import build_indexes
from intelligence.rag.retriever import HybridRetriever

AUDIT = Path(__file__).resolve().parents[1]
BASE_INDEX = Path("knowledge_base/indexes")


def main(directory):
    rebuild = build_indexes(faiss_dir=directory/"faiss", bm25_dir=directory/"bm25",
                            manifest_path=directory/"index_manifest.json")
    before = faiss.read_index(str(BASE_INDEX/"faiss/index.faiss"))
    after = faiss.read_index(str(directory/"faiss/index.faiss"))
    original = before.reconstruct_n(0, before.ntotal)
    rebuilt = after.reconstruct_n(0, after.ntotal)
    baseline = HybridRetriever.from_disk()
    candidate = HybridRetriever.from_disk(directory/"faiss", directory/"bm25")
    queries = [row.split("\t",2)[2] for row in (AUDIT/"datasets/retrieval.tsv").read_text().splitlines()
               if row and not row.startswith("#")][::10]
    rankings = []
    for query in queries:
        old_ids = [row.chunk_id for row in baseline.retrieve(query,top_k=8).results]
        new_ids = [row.chunk_id for row in candidate.retrieve(query,top_k=8).results]
        rankings.append({"query":query,"original":old_ids,"rebuild":new_ids,"same_order":old_ids==new_ids})
    report = {"count":after.ntotal,"dimension":after.d,"max_absolute_vector_delta":
              float(np.max(np.abs(original-rebuilt))),
              "source_hash_match":rebuild["source_hash"] ==
              json.loads((BASE_INDEX/"index_manifest.json").read_text())["source_hash"],
              "rankings":rankings}
    (AUDIT/"retrieval_results/rebuild.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-rebuild-") as directory:
        main(Path(directory))
