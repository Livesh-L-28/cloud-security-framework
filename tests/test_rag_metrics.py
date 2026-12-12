"""Unit tests for RAG evaluation metrics ensuring Recall@K <= Hit@K."""

from __future__ import annotations

import pytest

from evaluation.runners.rag_evaluator import _score_list


def test_rag_metrics_manual_calculation_and_recall_le_hit() -> None:
    """Verify P@K, R@K, MRR, and that Recall@5 <= Hit@5."""
    retrieved = ["C1", "C2", "C3", "C4", "C5"]
    relevant = {"C2", "C4", "C9"}

    m = _score_list(retrieved, relevant)
    assert m["p@1"] == pytest.approx(0.0)
    assert m["p@5"] == pytest.approx(2 / 5)
    assert m["r@5"] == pytest.approx(2 / 3)
    assert m["hit@5"] == pytest.approx(1.0)
    assert m["mrr"] == pytest.approx(0.5)
    assert m["r@5"] <= m["hit@5"]


def test_rag_metrics_rejects_empty_relevance_set() -> None:
    """Out-of-KB queries with empty relevance set must be excluded from IR averages."""
    with pytest.raises(ValueError, match="excluded"):
        _score_list(["C1"], set())
