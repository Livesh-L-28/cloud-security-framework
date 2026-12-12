"""Readiness rejects unprovisioned and corrupted local artifacts."""

from fastapi.testclient import TestClient

from backend.main import app


def test_readiness_never_reports_a_missing_index_ready(tmp_path, monkeypatch):
    monkeypatch.setenv("AEGIS_INDEX_DIR", str(tmp_path))
    monkeypatch.setenv("AEGIS_ENFORCE_READINESS", "1")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
