"""Persisted audit head tracks successful appends and detects history gaps."""

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend.service import _record_audit_event
from database.audit_chain import verify_chain
from database.models import AuditChainHeadORM, AuditEventORM, Base


def test_sqlite_audit_head_and_rollback(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'chain.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for key in ("first", "second"):
            _record_audit_event(db, key, "fixture", "TEST_APPEND", "TEST_ONLY", "TEST_ONLY")
        db.commit()
        _record_audit_event(db, "rolled-back", "fixture", "TEST_APPEND", "TEST_ONLY", "TEST_ONLY")
        db.rollback()
        rows = list(db.scalars(select(AuditEventORM).order_by(AuditEventORM.id)))
        head = db.get(AuditChainHeadORM, 1)
        assert len(rows) == 2
        assert verify_chain(rows, head.event_hash) == []
        assert "Unexpected chain head." in verify_chain(rows[:1], head.event_hash)
        rows[1].previous_hash = "0" * 64
        issues = verify_chain(rows, head.event_hash)
        assert "Multiple successors." in issues
        assert "Invalid row hash at 2." in issues
    engine.dispose()
