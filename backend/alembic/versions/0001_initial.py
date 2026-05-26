"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-25
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "telegram_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("source_secret", sa.String(length=128), nullable=False),
        sa.Column("bot_token_encrypted", sa.Text(), nullable=True),
        sa.Column("chat_id", sa.String(length=128), nullable=True),
        sa.Column("chat_title", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_telegram_sources_id", "telegram_sources", ["id"])
    op.create_index("ix_telegram_sources_user_id", "telegram_sources", ["user_id"])
    op.create_index("ix_telegram_sources_source_secret", "telegram_sources", ["source_secret"], unique=True)

    op.create_table(
        "trading_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("account_ref", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("encrypted_credentials", sa.Text(), nullable=True),
        sa.Column("balance", sa.Numeric(14, 2), nullable=False),
        sa.Column("currency", sa.String(length=12), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_trading_accounts_id", "trading_accounts", ["id"])
    op.create_index("ix_trading_accounts_user_id", "trading_accounts", ["user_id"])

    op.create_table(
        "risk_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("copying_enabled", sa.Boolean(), nullable=False),
        sa.Column("execution_mode", sa.String(length=32), nullable=False),
        sa.Column("risk_mode", sa.String(length=32), nullable=False),
        sa.Column("fixed_lot", sa.Numeric(12, 4), nullable=True),
        sa.Column("risk_percent", sa.Numeric(8, 4), nullable=True),
        sa.Column("max_daily_trades", sa.Integer(), nullable=False),
        sa.Column("max_open_trades", sa.Integer(), nullable=False),
        sa.Column("max_daily_loss", sa.Numeric(14, 2), nullable=True),
        sa.Column("require_stop_loss", sa.Boolean(), nullable=False),
        sa.Column("require_take_profit", sa.Boolean(), nullable=False),
        sa.Column("min_confidence", sa.Numeric(4, 2), nullable=False),
        sa.Column("allowed_symbols", sa.JSON(), nullable=False),
        sa.Column("symbol_mappings", sa.JSON(), nullable=False),
        sa.Column("slippage_points", sa.Integer(), nullable=False),
        sa.Column("allow_market_execution", sa.Boolean(), nullable=False),
        sa.Column("allow_pending_orders", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_risk_settings_id", "risk_settings", ["id"])
    op.create_index("uq_risk_settings_user_id", "risk_settings", ["user_id"], unique=True)

    op.create_table(
        "signals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("telegram_source_id", sa.Integer(), sa.ForeignKey("telegram_sources.id"), nullable=False),
        sa.Column("telegram_message_id", sa.String(length=128), nullable=False),
        sa.Column("telegram_chat_id", sa.String(length=128), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("raw_update", sa.JSON(), nullable=False),
        sa.Column("parsed_json", sa.JSON(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("intent", sa.String(length=32), nullable=True),
        sa.Column("symbol", sa.String(length=32), nullable=True),
        sa.Column("side", sa.String(length=8), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("is_edit", sa.Boolean(), nullable=False),
        sa.Column("duplicate_key", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_signals_id", "signals", ["id"])
    op.create_index("ix_signals_user_id", "signals", ["user_id"])
    op.create_index("ix_signals_telegram_source_id", "signals", ["telegram_source_id"])
    op.create_index("ix_signals_telegram_message_id", "signals", ["telegram_message_id"])
    op.create_index("ix_signals_telegram_chat_id", "signals", ["telegram_chat_id"])
    op.create_index("ix_signals_duplicate_key", "signals", ["duplicate_key"])

    op.create_table(
        "trades",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("signal_id", sa.Integer(), sa.ForeignKey("signals.id"), nullable=True),
        sa.Column("trading_account_id", sa.Integer(), sa.ForeignKey("trading_accounts.id"), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=True),
        sa.Column("entry_type", sa.String(length=32), nullable=True),
        sa.Column("entry_price", sa.Float(), nullable=True),
        sa.Column("stop_loss", sa.Float(), nullable=True),
        sa.Column("take_profit", sa.JSON(), nullable=False),
        sa.Column("lot_size", sa.Numeric(12, 4), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("execution_mode", sa.String(length=16), nullable=False),
        sa.Column("broker_order_id", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("opened_at", sa.DateTime(), nullable=True),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_trades_id", "trades", ["id"])
    op.create_index("ix_trades_user_id", "trades", ["user_id"])
    op.create_index("ix_trades_signal_id", "trades", ["signal_id"])
    op.create_index("ix_trades_trading_account_id", "trades", ["trading_account_id"])

    op.create_table(
        "execution_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("signal_id", sa.Integer(), sa.ForeignKey("signals.id"), nullable=True),
        sa.Column("trade_id", sa.Integer(), sa.ForeignKey("trades.id"), nullable=True),
        sa.Column("step", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("latency_ms", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_execution_logs_id", "execution_logs", ["id"])
    op.create_index("ix_execution_logs_user_id", "execution_logs", ["user_id"])
    op.create_index("ix_execution_logs_signal_id", "execution_logs", ["signal_id"])
    op.create_index("ix_execution_logs_trade_id", "execution_logs", ["trade_id"])


def downgrade() -> None:
    op.drop_table("execution_logs")
    op.drop_table("trades")
    op.drop_table("signals")
    op.drop_table("risk_settings")
    op.drop_table("trading_accounts")
    op.drop_table("telegram_sources")
    op.drop_table("users")
