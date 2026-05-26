"""add latency metrics to signals

Revision ID: 0002_latency_metrics
Revises: 0001_initial
Create Date: 2026-05-25
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_latency_metrics"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("signals", sa.Column("webhook_received_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("parser_started_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("parser_completed_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("validation_started_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("validation_completed_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("order_request_created_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("execution_adapter_called_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("execution_response_received_at", sa.DateTime(), nullable=True))
    op.add_column("signals", sa.Column("total_internal_latency_ms", sa.Float(), nullable=True))
    op.add_column("signals", sa.Column("parser_latency_ms", sa.Float(), nullable=True))
    op.add_column("signals", sa.Column("validation_latency_ms", sa.Float(), nullable=True))
    op.add_column("signals", sa.Column("execution_adapter_latency_ms", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("signals", "execution_adapter_latency_ms")
    op.drop_column("signals", "validation_latency_ms")
    op.drop_column("signals", "parser_latency_ms")
    op.drop_column("signals", "total_internal_latency_ms")
    op.drop_column("signals", "execution_response_received_at")
    op.drop_column("signals", "execution_adapter_called_at")
    op.drop_column("signals", "order_request_created_at")
    op.drop_column("signals", "validation_completed_at")
    op.drop_column("signals", "validation_started_at")
    op.drop_column("signals", "parser_completed_at")
    op.drop_column("signals", "parser_started_at")
    op.drop_column("signals", "webhook_received_at")

