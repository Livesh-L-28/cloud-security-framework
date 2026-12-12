"""Validate freshly built local artifacts and readiness fault behavior."""
import json
import os
from pathlib import Path
import tempfile

from intelligence.rag.indexing import build_indexes


def main(root):
    os.environ.update(DATABASE_URL=f"sqlite:///{root/'readiness.db'}", AEGIS_INDEX_DIR=str(root/'index'),
                      HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", AEGIS_ENFORCE_READINESS="1")
    index = root / "index"
    manifest = build_indexes(faiss_dir=index/"faiss", bm25_dir=index/"bm25",
                            manifest_path=index/"index_manifest.json")
    from fastapi.testclient import TestClient
    from backend.main import app

    artifact = index / "faiss/index.faiss"
    with TestClient(app) as client:
        ready = client.get("/ready")
        asset = artifact.read_bytes()
        artifact.write_bytes(b"Corrupt disposable fixture.")
        corrupt = client.get("/ready")
        artifact.rename(artifact.with_suffix(".disabled"))
        missing = client.get("/ready")
        artifact.write_bytes(asset)
        restored = client.get("/ready")
    result = {"manifest":manifest,"ready":ready.status_code,"corrupt":corrupt.status_code,
              "missing":missing.status_code,"restored":restored.status_code,"body":ready.json()}
    print(json.dumps(result,indent=2))
    assert (ready.status_code,corrupt.status_code,missing.status_code,restored.status_code) == (200,503,503,200)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-index-remediation-") as directory:
        main(Path(directory))
