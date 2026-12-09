"""Unit tests for text_cleaner.py."""

from __future__ import annotations

from intelligence.rag.text_cleaner import clean_text


def test_clean_text_normalizes_whitespace_and_page_artifacts() -> None:
    """Whitespace and standalone page numbers should be cleaned without losing tech content."""
    raw = (
        "## IAM Policy\r\n\r\n\r\n"
        "Page 1 of 5\r\n"
        'Condition: {"Bool": {"aws:SecureTransport": "true"}}   \n'
        "API path: /api/v1/users/{id}\n"
        "Page 2\n"
    )
    cleaned = clean_text(raw)
    assert "\r" not in cleaned
    assert "Page 1 of 5" not in cleaned
    assert "Page 2" not in cleaned
    assert 'Condition: {"Bool": {"aws:SecureTransport": "true"}}' in cleaned
    assert "API path: /api/v1/users/{id}" in cleaned
