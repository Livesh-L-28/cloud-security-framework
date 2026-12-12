"""Persist investigation lifecycle and a transactionally locked audit head."""

import sqlalchemy as sa
from alembic import op

revision = "0003_investigation_audit_head"
down_revision = "0002_add_users_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("security_analyses", sa.Column("investigation_status", sa.String(32),
                  nullable=False, server_default="COMPLETED_UNVERIFIED"))
    op.execute(sa.text("UPDATE security_analyses SET verification_passed = false"))
    op.create_table("audit_chain_head",
                    sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("event_hash", sa.String(64), nullable=True),
                    sa.CheckConstraint("id = 1", name="ck_audit_chain_singleton"))


def downgrade() -> None:
    op.drop_table("audit_chain_head")
    op.drop_column("security_analyses", "investigation_status")
