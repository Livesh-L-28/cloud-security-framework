"""Evaluate fixed human-assigned binary chunk labels against the persisted retriever."""
from collections import defaultdict
import hashlib
import json
from math import log2
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from intelligence.rag.retriever import HybridRetriever
from intelligence.rag.reranker import CrossEncoderReranker

AUDIT = Path(__file__).resolve().parents[1]
LABELS = AUDIT / "datasets/retrieval.tsv"
PREFIXES = {
    "S": "AWS-S3-SECURITY-E7D47B", "B": "AWS-S3-BLOCK-PUB-E1085B",
    "K": "AWS-S3-BUCKET-PO-4984EA", "P": "AWS-S3-SECURITY-243EE5",
    "O": "OWASP-OWASP-API-SE-81F0F0", "N": "NIST-NIST-CSF-B05670",
}


def metrics(ids, relevant, k):
    hits = [index for index, chunk in enumerate(ids[:k], 1) if chunk in relevant]
    return {
        "precision": len(hits) / k,
        "recall": len(hits) / len(relevant),
        "hit_rate": float(bool(hits)),
        "mrr": 1 / hits[0] if hits else 0.0,
        "ndcg": sum(1 / log2(i + 1) for i in hits) /
                sum(1 / log2(i + 1) for i in range(1, min(k, len(relevant)) + 1)),
    }


def main():
    known = metrics(["wrong", "right"], {"right", "missing"}, 2)
    assert all(known[key] == 0.5 for key in ("precision", "recall", "mrr"))
    assert 0.38 < known["ndcg"] < 0.39 and known["hit_rate"] == 1
    retriever = HybridRetriever.from_disk()
    reranker = CrossEncoderReranker()
    queries = [line.split("\t", 2) for line in LABELS.read_text().splitlines()
               if line and not line.startswith("#")]
    assert len(queries) == len({row[2] for row in queries}) == 100
    dataset_hash = hashlib.sha256(LABELS.read_bytes()).hexdigest()
    target = AUDIT / "retrieval_results/results.jsonl"
    done = {}
    if target.exists():
        for line in target.read_text().splitlines():
            item = json.loads(line)
            if item["dataset_sha256"] == dataset_hash:
                done[item["id"], item["strategy"]] = item

    with target.open("a") as stream:
        for i, (category, labels, query) in enumerate(queries, 1):
            relevant = {f"{PREFIXES[label[0]]}-{int(label[1:]):04d}"
                        for label in labels.split() if label != "-"}
            for strategy in ("faiss", "bm25", "hybrid_rrf", "hybrid_rerank8", "hybrid_rerank10"):
                if (i, strategy) in done:
                    continue
                start = perf_counter()
                if strategy.startswith("hybrid_rerank"):
                    candidate_k = 8 if strategy.endswith("8") else 10
                    candidates = retriever.retrieve(query, top_k=candidate_k).results
                    results = reranker.rerank(query, candidates, top_k=3)
                else:
                    results = retriever.retrieve(query, top_k=8, strategy=strategy).results
                row = {
                    "dataset_sha256": dataset_hash, "id": i, "category": category,
                    "query": query, "relevant": sorted(relevant), "strategy": strategy,
                    "ms": (perf_counter() - start) * 1000,
                    "retrieved": [{"chunk_id": r.chunk_id, "document_id": r.document_id,
                                   "document_title": r.document_title,
                                   "relevant": r.chunk_id in relevant} for r in results],
                }
                stream.write(json.dumps(row) + "\n")
                stream.flush()
                done[i, strategy] = row

    grouped = defaultdict(list)
    for row in done.values():
        grouped[row["strategy"]].append(row)
    summary = {}
    for strategy, group in grouped.items():
        labeled = [row for row in group if row["relevant"]]
        missing = [row for row in group if not row["relevant"]]
        latency = [row["ms"] for row in group]
        stats = {
            "in_kb": len(labeled), "out_of_kb": len(missing),
            "out_of_kb_empty": sum(not row["retrieved"] for row in missing),
            "mean_ms": mean(latency), "p50_ms": float(np.percentile(latency, 50)),
            "p95_ms": float(np.percentile(latency, 95)), "metrics": {},
        }
        for k in ((1, 3) if strategy.startswith("hybrid_rerank") else (1, 3, 5, 8)):
            scores = [metrics([r["chunk_id"] for r in row["retrieved"]], set(row["relevant"]), k)
                      for row in labeled]
            stats["metrics"][k] = {key: mean(score[key] for score in scores)
                                   for key in scores[0]}
        summary[strategy] = stats
    (AUDIT / "retrieval_results/summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
