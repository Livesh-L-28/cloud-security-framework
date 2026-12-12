"""Index scoped finding pages in ingestion order."""

from alembic import op

revision = "0004_finding_page_indexes"
down_revision = "0003_investigation_audit_head"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_findings_source_id", "findings", ["source", "id"])
    op.create_index("ix_findings_severity_id", "findings", ["severity", "id"])


def downgrade() -> None:
    op.drop_index("ix_findings_severity_id", table_name="findings")
    op.drop_index("ix_findings_source_id", table_name="findings")
