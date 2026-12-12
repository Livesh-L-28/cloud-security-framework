"""Perform local SQLite hash-chain and invalid index checks on isolated data."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

AUDIT = Path(__file__).resolve().parents[1]
FIELDS = ("event_id","timestamp","target_id","actor","action","previous_status","new_status",
          "evidence_references","governance_decision","approval_reference","previous_hash")


def digest(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True,default=str).encode()).hexdigest()


def verify(records):
    previous = "0"*64
    for record in records:
        payload = {key:record[key] for key in FIELDS}
        if record["previous_hash"] != previous or record["event_hash"] != digest(payload):
            return False
        previous = record["event_hash"]
    return True


def main(directory):
    os.environ["DATABASE_URL"] = f"sqlite:///{directory}/integrity.db"
    from sqlalchemy import select, text
    from backend.service import create_finding
    from database.models import AuditEventORM
    from database.session import SessionLocal, engine, init_db
    from intelligence.llm.response_schema import FindingInput
    from intelligence.rag.vector_store import FaissVectorStore

    init_db()
    now = datetime(2026,12,9,12,tzinfo=timezone.utc)
    with SessionLocal() as db:
        foreign_key_pragma = db.scalar(text("PRAGMA foreign_keys"))
        for number in range(3):
            create_finding(db,FindingInput(
                finding_id=f"INTEGRITY-SYNTHETIC-{number}",source="AWS",
                resource_id=f"integrity-resource-{number}",resource_type="S3",
                finding_type="integrity_fixture",severity="LOW",confidence=0.8,
                description="Synthetic local audit record.",timestamp=now,is_synthetic=True,
            ),actor="integrity-fixture")
    engine.dispose()
    records = []
    with SessionLocal() as db:
        for item in db.scalars(select(AuditEventORM).order_by(AuditEventORM.id)):
            row = {key:getattr(item,key) for key in FIELDS}
            row["timestamp"] = row["timestamp"].replace(tzinfo=timezone.utc).isoformat()
            row["event_hash"] = item.event_hash
            records.append(row)
    report = {
        "sqlite_foreign_keys_pragma":foreign_key_pragma,"rows_after_reconnect":len(records),
        "original_chain_verifies":verify(records),
        "changed_event_detected":not verify([{**records[0],"new_status":"ALTERED"},*records[1:]]),
        "internal_deletion_detected":not verify([records[0],records[2]]),
        "reordering_detected":not verify([records[1],records[0],records[2]]),
        "inserted_event_detected":not verify([records[0],records[0],*records[1:]]),
        "suffix_removal_detected_without_external_head":not verify(records[:2]),
        "index_failures":{},
    }
    target = Path(directory) / "broken-index"
    for case in ("missing","corrupt"):
        if case == "corrupt":
            target.mkdir()
            shutil.copy("knowledge_base/indexes/faiss/metadata.jsonl",target / "metadata.jsonl")
            (target / "index.faiss").write_bytes(b"isolated audit fixture")
        try:
            FaissVectorStore.load(target)
        except Exception as error:
            report["index_failures"][case] = {"status":"PASS","type":type(error).__name__}
        else:
            report["index_failures"][case] = {"status":"FAIL"}
    (AUDIT / "security/integrity.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-integrity-") as directory:
        main(directory)
