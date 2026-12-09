"""End-to-end knowledge-base ingestion pipeline with manifest tracking and CLI."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from intelligence.rag.chunking import chunk_sections
from intelligence.rag.document_loader import (
    SUPPORTED_EXTENSIONS,
    DocumentLoadError,
    DocumentSection,
    load_document,
)
from intelligence.rag.metadata import (
    DEFAULT_THREAT_CATEGORIES,
    DocumentMetadata,
    ProcessedChunk,
    SourceCategory,
    generate_document_id,
)
from intelligence.rag.text_cleaner import clean_text

KNOWN_SOURCE_URLS: dict[tuple[str, str], str] = {
    ("AWS", "s3-security.html"): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
    (
        "AWS",
        "s3-block-public-access.html",
    ): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html",
    (
        "AWS",
        "s3-security-best-practices.html",
    ): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html",
    (
        "AWS",
        "s3-bucket-policies.html",
    ): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-policies.html",
    ("OWASP", "owasp-api-security.html"): "https://owasp.org/API-Security/",
    ("NIST", "nist-csf.html"): "https://www.nist.gov/cyberframework",
}


KNOWN_SOURCE_URLS: dict[tuple[str, str], str] = {
    ("AWS", "s3-security.html"): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html",
    (
        "AWS",
        "s3-block-public-access.html",
    ): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html",
    (
        "AWS",
        "s3-security-best-practices.html",
    ): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html",
    (
        "AWS",
        "s3-bucket-policies.html",
    ): "https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-policies.html",
    ("OWASP", "owasp-api-security.html"): "https://owasp.org/API-Security/",
    ("NIST", "nist-csf.html"): "https://www.nist.gov/cyberframework",
}


def _load_manifest(manifest_path: Path) -> dict[str, Any]:
    if manifest_path.exists():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    return {"documents": {}, "updated_at": None}


def _save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest["updated_at"] = datetime.now(UTC).isoformat()
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def ingest_document(
    file_path: str | Path,
    source_category: SourceCategory,
    processed_dir: str | Path = "knowledge_base/processed",
    manifest_path: str | Path = "knowledge_base/manifests/ingestion_manifest.json",
    document_title: str | None = None,
    source_url: str | None = None,
    topic: str | None = None,
    threat_category: str | None = None,
    target_tokens: int = 600,
    overlap_tokens: int = 90,
    force: bool = False,
) -> dict[str, Any]:
    """Ingest a single document, validate chunks, persist JSONL, and update manifest."""
    path = Path(file_path)
    processed_root = Path(processed_dir)
    manifest_file = Path(manifest_path)

    doc_id = generate_document_id(source_category, topic, path.name)
    resolved_url = source_url or KNOWN_SOURCE_URLS.get((source_category.value, path.name))
    manifest = _load_manifest(manifest_file)

    if not force and doc_id in manifest["documents"]:
        existing = manifest["documents"][doc_id]
        if existing.get("status") == "ingested":
            return {
                "document_id": doc_id,
                "filename": path.name,
                "source_url": existing.get("source_url"),
                "status": "skipped_duplicate",
                "chunks_written": 0,
            }

    try:
        loaded = load_document(path, source_url=resolved_url)
        cleaned_sections = [
            DocumentSection(
                text=clean_text(sec.text),
                section=sec.section,
                page_number=sec.page_number,
                source_url=sec.source_url,
            )
            for sec in loaded.sections
        ]
        cleaned_sections = [sec for sec in cleaned_sections if sec.text]

        resolved_title = document_title or loaded.title or path.stem.replace("-", " ").title()
        doc_meta = DocumentMetadata(
            document_id=doc_id,
            source_category=source_category,
            document_title=resolved_title,
            source_url=loaded.source_url,
            filename=loaded.filename,
            topic=topic,
            threat_category=threat_category or DEFAULT_THREAT_CATEGORIES[source_category],
        )

        chunks: list[ProcessedChunk] = chunk_sections(
            cleaned_sections,
            doc_meta=doc_meta,
            target_tokens=target_tokens,
            overlap_tokens=overlap_tokens,
        )

        processed_root.mkdir(parents=True, exist_ok=True)
        out_file = processed_root / f"{source_category.value.lower()}_chunks.jsonl"
        with out_file.open("a", encoding="utf-8") as fh:
            for chunk in chunks:
                fh.write(chunk.model_dump_json() + "\n")

        record = {
            "document_id": doc_id,
            "filename": loaded.filename,
            "source_category": source_category.value,
            "document_title": resolved_title,
            "source_url": loaded.source_url,
            "status": "ingested",
            "chunks_written": len(chunks),
            "output_file": str(out_file),
            "ingested_at": datetime.now(UTC).isoformat(),
            "error": None,
        }
        manifest["documents"][doc_id] = record
        _save_manifest(manifest_file, manifest)
        return record

    except (DocumentLoadError, ValueError) as exc:
        record = {
            "document_id": doc_id,
            "filename": path.name,
            "source_category": source_category.value,
            "status": "failed",
            "chunks_written": 0,
            "error": str(exc),
            "ingested_at": datetime.now(UTC).isoformat(),
        }
        manifest["documents"][doc_id] = record
        _save_manifest(manifest_file, manifest)
        return record


def ingest_directory(
    input_dir: str | Path,
    source_category: SourceCategory,
    processed_dir: str | Path = "knowledge_base/processed",
    manifest_path: str | Path = "knowledge_base/manifests/ingestion_manifest.json",
    target_tokens: int = 600,
    overlap_tokens: int = 90,
    force: bool = False,
) -> list[dict[str, Any]]:
    """Discover and ingest all supported documents in a directory."""
    root = Path(input_dir)
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Input directory not found: {root}")

    results: list[dict[str, Any]] = []
    for path in sorted(root.iterdir()):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            results.append(
                ingest_document(
                    file_path=path,
                    source_category=source_category,
                    processed_dir=processed_dir,
                    manifest_path=manifest_path,
                    target_tokens=target_tokens,
                    overlap_tokens=overlap_tokens,
                    force=force,
                )
            )
    return results


def main() -> None:
    """CLI entry point for running knowledge-base ingestion."""
    parser = argparse.ArgumentParser(description="Ingest security documents into the KB.")
    parser.add_argument(
        "--category",
        required=True,
        choices=[c.value for c in SourceCategory],
        help="Source category (AWS, OWASP, NIST).",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to a document file or directory.",
    )
    parser.add_argument(
        "--processed-dir",
        default="knowledge_base/processed",
        help="Directory for processed JSONL chunk files.",
    )
    parser.add_argument(
        "--manifest",
        default="knowledge_base/manifests/ingestion_manifest.json",
        help="Path to the ingestion manifest JSON file.",
    )
    parser.add_argument("--source-url", default=None, help="Optional verified source URL.")
    parser.add_argument("--force", action="store_true", help="Re-ingest even if already present.")
    args = parser.parse_args()

    category = SourceCategory(args.category)
    target = Path(args.input)
    if target.is_dir():
        summary = ingest_directory(
            input_dir=target,
            source_category=category,
            processed_dir=args.processed_dir,
            manifest_path=args.manifest,
            force=args.force,
        )
    else:
        summary = [
            ingest_document(
                file_path=target,
                source_category=category,
                processed_dir=args.processed_dir,
                manifest_path=args.manifest,
                source_url=args.source_url,
                force=args.force,
            )
        ]

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
