"""stocks watchlist prices

Revision ID: 202607020004
Revises: 202607020003
Create Date: 2026-07-02 00:00:03.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "202607020004"
down_revision = "202607020003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stocks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("exchange", sa.String(length=40), nullable=True),
        sa.Column("asset_class", sa.String(length=40), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stocks_id"), "stocks", ["id"], unique=False)
    op.create_index(op.f("ix_stocks_symbol"), "stocks", ["symbol"], unique=True)

    op.create_table(
        "watchlist_symbols",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("stock_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["stock_id"], ["stocks.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stock_id"),
    )
    op.create_index(op.f("ix_watchlist_symbols_id"), "watchlist_symbols", ["id"], unique=False)

    op.create_table(
        "daily_prices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("stock_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("trading_date", sa.Date(), nullable=False),
        sa.Column("open", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("high", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("low", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("close", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=False),
        sa.Column("vwap", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("trade_count", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["stock_id"], ["stocks.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stock_id", "trading_date", name="uq_daily_prices_stock_date"),
    )
    op.create_index(op.f("ix_daily_prices_id"), "daily_prices", ["id"], unique=False)
    op.create_index(op.f("ix_daily_prices_stock_id"), "daily_prices", ["stock_id"], unique=False)
    op.create_index(op.f("ix_daily_prices_symbol"), "daily_prices", ["symbol"], unique=False)
    op.create_index(
        op.f("ix_daily_prices_trading_date"),
        "daily_prices",
        ["trading_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_daily_prices_trading_date"), table_name="daily_prices")
    op.drop_index(op.f("ix_daily_prices_symbol"), table_name="daily_prices")
    op.drop_index(op.f("ix_daily_prices_stock_id"), table_name="daily_prices")
    op.drop_index(op.f("ix_daily_prices_id"), table_name="daily_prices")
    op.drop_table("daily_prices")
    op.drop_index(op.f("ix_watchlist_symbols_id"), table_name="watchlist_symbols")
    op.drop_table("watchlist_symbols")
    op.drop_index(op.f("ix_stocks_symbol"), table_name="stocks")
    op.drop_index(op.f("ix_stocks_id"), table_name="stocks")
    op.drop_table("stocks")
