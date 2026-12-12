"""RAG Retrieval Evaluator comparing FAISS-only, BM25-only, Hybrid RRF, and Reranking."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

from intelligence.rag.embeddings import EmbeddingEngine
from intelligence.rag.fusion import reciprocal_rank_fusion
from intelligence.rag.keyword_search import BM25KeywordSearch
from intelligence.rag.reranker import CrossEncoderReranker
from intelligence.rag.vector_store import FaissVectorStore


def _dcg(rels: list[int], k: int) -> float:
    return sum(rel / math.log2(idx + 2) for idx, rel in enumerate(rels[:k]))


def _ndcg(retrieved_ids: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 1.0 if not retrieved_ids else 0.0
    rels = [1 if cid in relevant else 0 for cid in retrieved_ids[:k]]
    ideal = sorted([1] * min(len(relevant), k) + [0] * max(0, k - len(relevant)), reverse=True)
    idcg = _dcg(ideal, k)
    return _dcg(rels, k) / idcg if idcg > 0 else 0.0


def _score_list(retrieved_ids: list[str], relevant: set[str]) -> dict[str, float]:
    if not relevant:
        raise ValueError("Queries with empty relevance set must be excluded from IR averages.")
    p_at = {k: len(set(retrieved_ids[:k]) & relevant) / k for k in (1, 3, 5, 10)}
    r_at = {k: len(set(retrieved_ids[:k]) & relevant) / len(relevant) for k in (3, 5, 10)}
    mrr = 0.0
    for idx, cid in enumerate(retrieved_ids, start=1):
        if cid in relevant:
            mrr = 1.0 / idx
            break
    return {
        "p@1": p_at[1], "p@3": p_at[3], "p@5": p_at[5], "p@10": p_at[10],
        "r@3": r_at[3], "r@5": r_at[5], "r@10": r_at[10],
        "mrr": mrr,
        "ndcg@5": _ndcg(retrieved_ids, relevant, 5),
        "ndcg@10": _ndcg(retrieved_ids, relevant, 10),
        "hit@5": 1.0 if (set(retrieved_ids[:5]) & relevant) else 0.0,
    }


def evaluate_dataset(dataset_path: str, output_summary_path: str) -> dict:
    queries = [
        json.loads(line)
        for line in Path(dataset_path).read_text().splitlines()
        if line.strip()
    ]
    engine = EmbeddingEngine()
    vs = FaissVectorStore.load("knowledge_base/indexes/faiss")
    bm25 = BM25KeywordSearch.load("knowledge_base/indexes/bm25")
    reranker = CrossEncoderReranker()

    # Warm up models once
    _ = engine.encode_query("warmup")
    _ = reranker.rerank("warmup", [], top_k=1)

    configs: dict[str, list[tuple[dict[str, float], float]]] = {
        "A_faiss": [],
        "B_bm25": [],
        "C_hybrid_rrf": [],
        "D_hybrid_rerank": [],
    }
    out_of_kb_count = 0

    for q in queries:
        q_text = q["query"]
        rel = set(q["relevant_chunk_ids"])
        if not rel:
            out_of_kb_count += 1
            continue

        t0 = time.perf_counter()
        q_vec = engine.encode_query(q_text)
        dense = vs.search(q_vec, top_k=10)
        t_dense = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        kw = bm25.search(q_text, top_k=10)
        t_bm25 = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        fused = reciprocal_rank_fusion(dense, kw, k=60, top_k=10)
        t_rrf = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        reranked = reranker.rerank(q_text, fused, top_k=10)
        t_rerank = (time.perf_counter() - t0) * 1000

        ids_a = [c.metadata.chunk_id for c, _, _ in dense]
        ids_b = [c.metadata.chunk_id for c, _, _ in kw]
        ids_c = [c.chunk_id for c in fused]
        ids_d = [c.chunk_id for c in reranked]

        s_a = _score_list(ids_a, rel)
        s_b = _score_list(ids_b, rel)
        s_c = _score_list(ids_c, rel)
        s_d = _score_list(ids_d, rel)

        configs["A_faiss"].append((s_a, t_dense))
        configs["B_bm25"].append((s_b, t_bm25))
        configs["C_hybrid_rrf"].append((s_c, t_dense + t_bm25 + t_rrf))
        configs["D_hybrid_rerank"].append((s_d, t_dense + t_bm25 + t_rrf + t_rerank))

    summary: dict[str, object] = {
        "total_queries": len(queries),
        "in_kb_queries": len(queries) - out_of_kb_count,
        "out_of_kb_queries": out_of_kb_count,
    }
    for name, entries in configs.items():
        n = len(entries)
        keys = entries[0][0].keys()
        avg = {k: round(sum(e[0][k] for e in entries) / n, 4) for k in keys}
        avg["mean_latency_ms"] = round(sum(e[1] for e in entries) / n, 2)
        summary[name] = avg

    out_path = Path(output_summary_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main() -> None:
    s60 = evaluate_dataset(
        "evaluation/datasets/retrieval_eval.jsonl",
        "evaluation/reports/phase4/rag_60q_corrected.json",
    )
    s30 = evaluate_dataset(
        "evaluation/datasets/held_out_retrieval_eval.jsonl",
        "evaluation/reports/phase4/rag_30q_held_out_corrected.json",
    )
    print(json.dumps({"60q": s60, "30q_held_out": s30}, indent=2))


if __name__ == "__main__":
    main()
