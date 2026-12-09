"""Unit tests for ingestion.py."""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.rag.ingestion import ingest_directory, ingest_document
from intelligence.rag.metadata import SourceCategory


def test_ingest_document_persistence_and_duplicate_skip(tmp_path: Path) -> None:
    """Ingesting a document should write JSONL chunks, update manifest, and skip duplicates."""
    src_file = tmp_path / "s3_guide.md"
    src_file.write_text("# S3 Security\n\nAlways enable Block Public Access.", encoding="utf-8")

    processed_dir = tmp_path / "processed"
    manifest_path = tmp_path / "manifests" / "ingestion_manifest.json"

    first = ingest_document(
        file_path=src_file,
        source_category=SourceCategory.AWS,
        processed_dir=processed_dir,
        manifest_path=manifest_path,
        topic="S3",
    )
    assert first["status"] == "ingested"
    assert first["chunks_written"] == 1

    jsonl_path = processed_dir / "aws_chunks.jsonl"
    assert jsonl_path.exists()
    lines = jsonl_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["metadata"]["source_category"] == "AWS"

    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert first["document_id"] in manifest["documents"]

    second = ingest_document(
        file_path=src_file,
        source_category=SourceCategory.AWS,
        processed_dir=processed_dir,
        manifest_path=manifest_path,
        topic="S3",
    )
    assert second["status"] == "skipped_duplicate"


def test_ingest_directory_records_failures_without_crashing(tmp_path: Path) -> None:
    """Directory ingestion should process valid files and record failed/empty files."""
    input_dir = tmp_path / "owasp"
    input_dir.mkdir()
    (input_dir / "bola.txt").write_text("Broken Object Level Authorization.", encoding="utf-8")
    (input_dir / "empty.txt").write_text("   ", encoding="utf-8")

    results = ingest_directory(
        input_dir=input_dir,
        source_category=SourceCategory.OWASP,
        processed_dir=tmp_path / "processed",
        manifest_path=tmp_path / "manifests" / "ingestion_manifest.json",
    )
    statuses = {r["filename"]: r["status"] for r in results}
    assert statuses["bola.txt"] == "ingested"
    assert statuses["empty.txt"] == "failed"


def test_source_url_persisted_in_jsonl_manifest_and_duplicate_rerun(tmp_path: Path) -> None:
    """Source URL should be persisted in chunks, JSONL, manifest, and duplicate reruns."""
    src_file = tmp_path / "s3_guide.md"
    src_file.write_text("# S3 Security\n\nEnable Block Public Access.", encoding="utf-8")
    url = "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html"

    processed_dir = tmp_path / "processed"
    manifest_path = tmp_path / "manifests" / "ingestion_manifest.json"

    first = ingest_document(
        file_path=src_file,
        source_category=SourceCategory.AWS,
        processed_dir=processed_dir,
        manifest_path=manifest_path,
        source_url=url,
    )
    assert first["source_url"] == url

    chunk_payload = json.loads(
        (processed_dir / "aws_chunks.jsonl").read_text(encoding="utf-8").strip().splitlines()[0]
    )
    assert chunk_payload["metadata"]["source_url"] == url

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["documents"][first["document_id"]]["source_url"] == url

    second = ingest_document(
        file_path=src_file,
        source_category=SourceCategory.AWS,
        processed_dir=processed_dir,
        manifest_path=manifest_path,
        source_url=url,
    )
    assert second["status"] == "skipped_duplicate"
    assert second["source_url"] == url


def test_document_without_url_retains_null(tmp_path: Path) -> None:
    """Manually supplied documents without a known URL should retain null."""
    src_file = tmp_path / "custom_note.txt"
    src_file.write_text("Internal security note.", encoding="utf-8")

    processed_dir = tmp_path / "processed"
    manifest_path = tmp_path / "manifests" / "ingestion_manifest.json"

    result = ingest_document(
        file_path=src_file,
        source_category=SourceCategory.AWS,
        processed_dir=processed_dir,
        manifest_path=manifest_path,
    )
    assert result["source_url"] is None

    chunk_payload = json.loads(
        (processed_dir / "aws_chunks.jsonl").read_text(encoding="utf-8").strip().splitlines()[0]
    )
    assert chunk_payload["metadata"]["source_url"] is None
