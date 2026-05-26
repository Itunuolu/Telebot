"""add telegram source allowlist controls

Revision ID: 0003_source_allowlist
Revises: 0002_latency_metrics
Create Date: 2026-05-26
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0003_source_allowlist"
down_revision = "0002_latency_metrics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
    op.add_column(
        "telegram_sources",
        sa.Column("allowed_chat_ids", json_type, nullable=False, server_default="[]"),
    )
    op.add_column(
        "telegram_sources",
        sa.Column("allow_unknown_chats", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.alter_column("telegram_sources", "allowed_chat_ids", server_default=None)
    op.alter_column("telegram_sources", "allow_unknown_chats", server_default=None)


def downgrade() -> None:
    op.drop_column("telegram_sources", "allow_unknown_chats")
    op.drop_column("telegram_sources", "allowed_chat_ids")
