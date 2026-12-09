"""Unit and optional integration tests for embeddings.py."""

from __future__ import annotations

from unittest.mock import MagicMock

import numpy as np
import pytest

from intelligence.rag.embeddings import EmbeddingEngine


def _mock_engine() -> EmbeddingEngine:
    engine = EmbeddingEngine(model_name="mock-model")
    mock_model = MagicMock()
    mock_model.get_sentence_embedding_dimension.return_value = 4

    def _encode(texts, **kwargs):
        arr = np.ones((len(texts), 4), dtype=np.float32) * 0.5
        return arr

    mock_model.encode.side_effect = _encode
    engine._model = mock_model
    return engine


def test_encode_texts_shape_and_normalization() -> None:
    """Encoded vectors should be float32 with expected shape and unit norm."""
    engine = _mock_engine()
    vecs = engine.encode_texts(["S3 public access", "IAM least privilege"])
    assert vecs.shape == (2, 4)
    assert vecs.dtype == np.float32
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0)


def test_encode_empty_input_and_empty_query() -> None:
    """Empty list returns (0, dim) array; empty query raises ValueError."""
    engine = _mock_engine()
    empty = engine.encode_texts([])
    assert empty.shape == (0, 4)

    with pytest.raises(ValueError, match="Query cannot be empty"):
        engine.encode_query("   ")


@pytest.mark.integration
def test_real_sentence_transformer_embedding() -> None:
    """Optional integration test loading all-MiniLM-L6-v2."""
    engine = EmbeddingEngine()
    vec = engine.encode_query("How can an S3 bucket become publicly accessible?")
    assert vec.shape == (384,)
    assert np.isclose(np.linalg.norm(vec), 1.0, atol=1e-4)
