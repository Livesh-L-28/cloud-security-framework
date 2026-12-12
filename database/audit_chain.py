"""Database-backed audit append serialization and integrity verification."""

import hashlib
import json
from collections import Counter
from datetime import UTC

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from database.models import AuditChainHeadORM, AuditEventORM

ROOT_HASH = "0" * 64
_HASH_FIELDS = (
    "event_id", "timestamp", "target_id", "actor", "action", "previous_status", "new_status",
    "evidence_references", "governance_decision", "approval_reference", "previous_hash",
)


def event_digest(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def verify_chain(rows: list[AuditEventORM], expected_head: str | None = None) -> list[str]:
    """Check hashes, predecessor topology, database ID order and the expected head."""
    issues = []
    ordered = sorted(rows, key=lambda row: row.id)
    hashes = {row.event_hash for row in ordered}
    fanout = Counter(row.previous_hash for row in ordered)
    if len(hashes) != len(ordered):
        issues.append("Duplicate event hash.")
    if ordered and fanout[ROOT_HASH] != 1:
        issues.append("Unexpected number of roots.")
    if any(count > 1 for count in fanout.values()):
        issues.append("Multiple successors.")
    if any(parent != ROOT_HASH and parent not in hashes for parent in fanout):
        issues.append("Missing predecessor.")

    successors = {row.previous_hash: row.event_hash for row in ordered}
    visited = set()
    current = ROOT_HASH
    while current in successors:
        current = successors[current]
        if current in visited:
            issues.append("Cycle reachable from root.")
            break
        visited.add(current)
    if len(visited) != len(ordered):
        issues.append("Disconnected or cyclic segment.")
    predecessors = {row.event_hash: row.previous_hash for row in ordered}
    checked = {ROOT_HASH}
    for identifier in predecessors:
        path = set()
        current = identifier
        while current in predecessors and current not in checked and current not in path:
            path.add(current)
            current = predecessors[current]
        if current in path:
            issues.append("Cycle in predecessor topology.")
            break
        checked.update(path)

    previous = ROOT_HASH
    for row in ordered:
        payload = {field: getattr(row, field) for field in _HASH_FIELDS}
        stamp = row.timestamp
        payload["timestamp"] = (stamp.replace(tzinfo=UTC) if stamp.tzinfo is None else stamp.astimezone(UTC)).isoformat()
        if event_digest(payload) != row.event_hash:
            issues.append(f"Invalid row hash at {row.id}.")
        if row.previous_hash != previous:
            issues.append(f"Invalid sequence ordering at {row.id}.")
        previous = row.event_hash
    if expected_head is not None and previous != expected_head:
        issues.append("Unexpected chain head.")
    return issues


def lock_head(db: Session) -> AuditChainHeadORM:
    """Acquire a transaction-held write lock on the singleton chain-head row."""
    dialect = db.get_bind().dialect.name
    insert = {"postgresql": postgres_insert, "sqlite": sqlite_insert}[dialect]
    with db.no_autoflush:
        db.execute(insert(AuditChainHeadORM).values(id=1).on_conflict_do_nothing(index_elements=["id"]))
        # Updating the same row serializes writers on PostgreSQL and SQLite without a process lock.
        head = db.scalars(update(AuditChainHeadORM).where(AuditChainHeadORM.id == 1)
                          .values(id=1).returning(AuditChainHeadORM),
                          execution_options={"populate_existing": True}).one()
        latest = db.scalars(select(AuditEventORM).order_by(AuditEventORM.id.desc()).limit(1)).first()
        latest_hash = latest.event_hash if latest else ROOT_HASH
        if head.event_hash is None:
            issues = verify_chain(list(db.scalars(select(AuditEventORM))), latest_hash)
            if issues:
                raise RuntimeError("Existing audit history failed integrity verification: " + "; ".join(issues[:5]))
            head.event_hash = latest_hash
        elif latest_hash != head.event_hash:
            raise RuntimeError("Persisted audit history and chain head disagree.")
        return head
