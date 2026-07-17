"""articles recommendations alerts

Revision ID: 202607020005
Revises: 202607020004
Create Date: 2026-07-02 00:00:04.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "202607020005"
down_revision = "202607020004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("source_type", sa.String(length=40), nullable=False),
        sa.Column("url", sa.String(length=1024), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("data_classification", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url"),
    )
    op.create_index(op.f("ix_sources_data_classification"), "sources", ["data_classification"])
    op.create_index(op.f("ix_sources_id"), "sources", ["id"])

    op.create_table(
        "openai_audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_type", sa.String(length=80), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=False),
        sa.Column("prompt_ref", sa.String(length=160), nullable=False),
        sa.Column("response_ref", sa.String(length=160), nullable=False),
        sa.Column("parsed_result_json", sa.Text(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(precision=18, scale=8), nullable=True),
        sa.Column("related_entity_type", sa.String(length=120), nullable=True),
        sa.Column("related_entity_id", sa.String(length=120), nullable=True),
        sa.Column("data_classification", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_openai_audit_logs_data_classification"),
        "openai_audit_logs",
        ["data_classification"],
    )
    op.create_index(op.f("ix_openai_audit_logs_id"), "openai_audit_logs", ["id"])
    op.create_index(op.f("ix_openai_audit_logs_task_type"), "openai_audit_logs", ["task_type"])

    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("canonical_url", sa.String(length=2048), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("author", sa.String(length=255), nullable=True),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("analysis_status", sa.String(length=40), nullable=False),
        sa.Column("openai_audit_id", sa.Integer(), nullable=True),
        sa.Column("data_classification", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["openai_audit_id"], ["openai_audit_logs.id"]),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "canonical_url",
            "data_classification",
            name="uq_articles_canonical_url_classification",
        ),
    )
    op.create_index(op.f("ix_articles_data_classification"), "articles", ["data_classification"])
    op.create_index(op.f("ix_articles_id"), "articles", ["id"])
    op.create_index(op.f("ix_articles_source_id"), "articles", ["source_id"])

    op.create_table(
        "article_contents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=False),
        sa.Column("content_text", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=128), nullable=False),
        sa.Column("compression_method", sa.String(length=40), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["article_id"], ["articles.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("article_id"),
    )
    op.create_index(op.f("ix_article_contents_content_hash"), "article_contents", ["content_hash"])
    op.create_index(op.f("ix_article_contents_id"), "article_contents", ["id"])

    op.create_table(
        "article_stock_links",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=False),
        sa.Column("stock_id", sa.Integer(), nullable=True),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("relationship_type", sa.String(length=80), nullable=False),
        sa.Column("sentiment_score", sa.Integer(), nullable=False),
        sa.Column("impact_score", sa.Integer(), nullable=False),
        sa.Column("confidence_score", sa.Integer(), nullable=False),
        sa.Column("reasoning_summary", sa.Text(), nullable=False),
        sa.Column("openai_audit_id", sa.Integer(), nullable=True),
        sa.Column("data_classification", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["article_id"], ["articles.id"]),
        sa.ForeignKeyConstraint(["openai_audit_id"], ["openai_audit_logs.id"]),
        sa.ForeignKeyConstraint(["stock_id"], ["stocks.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("article_id", "symbol", name="uq_article_stock_links_article_symbol"),
    )
    op.create_index(
        op.f("ix_article_stock_links_article_id"),
        "article_stock_links",
        ["article_id"],
    )
    op.create_index(
        op.f("ix_article_stock_links_data_classification"),
        "article_stock_links",
        ["data_classification"],
    )
    op.create_index(op.f("ix_article_stock_links_id"), "article_stock_links", ["id"])
    op.create_index(op.f("ix_article_stock_links_symbol"), "article_stock_links", ["symbol"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("stock_id", sa.Integer(), nullable=True),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("profile", sa.String(length=40), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("generated_at", sa.DateTime(), nullable=False),
        sa.Column("openai_audit_id", sa.Integer(), nullable=True),
        sa.Column("data_classification", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["openai_audit_id"], ["openai_audit_logs.id"]),
        sa.ForeignKeyConstraint(["stock_id"], ["stocks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_recommendations_data_classification"),
        "recommendations",
        ["data_classification"],
    )
    op.create_index(op.f("ix_recommendations_id"), "recommendations", ["id"])
    op.create_index(op.f("ix_recommendations_symbol"), "recommendations", ["symbol"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("severity", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("symbol", sa.String(length=20), nullable=True),
        sa.Column("related_entity_type", sa.String(length=120), nullable=True),
        sa.Column("related_entity_id", sa.String(length=120), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
        sa.Column("data_classification", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_alerts_data_classification"), "alerts", ["data_classification"])
    op.create_index(op.f("ix_alerts_id"), "alerts", ["id"])
    op.create_index(op.f("ix_alerts_status"), "alerts", ["status"])
    op.create_index(op.f("ix_alerts_symbol"), "alerts", ["symbol"])

    op.create_table(
        "recommendation_inputs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=120), nullable=False),
        sa.Column("weight", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recommendation_inputs_id"), "recommendation_inputs", ["id"])
    op.create_index(
        op.f("ix_recommendation_inputs_recommendation_id"),
        "recommendation_inputs",
        ["recommendation_id"],
    )

    op.create_table(
        "recommendation_decisions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(length=40), nullable=False),
        sa.Column("notes", sa.String(length=1000), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recommendation_decisions_id"), "recommendation_decisions", ["id"])
    op.create_index(
        op.f("ix_recommendation_decisions_recommendation_id"),
        "recommendation_decisions",
        ["recommendation_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_recommendation_decisions_recommendation_id"),
        table_name="recommendation_decisions",
    )
    op.drop_index(op.f("ix_recommendation_decisions_id"), table_name="recommendation_decisions")
    op.drop_table("recommendation_decisions")
    op.drop_index(
        op.f("ix_recommendation_inputs_recommendation_id"),
        table_name="recommendation_inputs",
    )
    op.drop_index(op.f("ix_recommendation_inputs_id"), table_name="recommendation_inputs")
    op.drop_table("recommendation_inputs")
    op.drop_index(op.f("ix_alerts_symbol"), table_name="alerts")
    op.drop_index(op.f("ix_alerts_status"), table_name="alerts")
    op.drop_index(op.f("ix_alerts_id"), table_name="alerts")
    op.drop_index(op.f("ix_alerts_data_classification"), table_name="alerts")
    op.drop_table("alerts")
    op.drop_index(op.f("ix_recommendations_symbol"), table_name="recommendations")
    op.drop_index(op.f("ix_recommendations_id"), table_name="recommendations")
    op.drop_index(op.f("ix_recommendations_data_classification"), table_name="recommendations")
    op.drop_table("recommendations")
    op.drop_index(op.f("ix_article_stock_links_symbol"), table_name="article_stock_links")
    op.drop_index(op.f("ix_article_stock_links_id"), table_name="article_stock_links")
    op.drop_index(
        op.f("ix_article_stock_links_data_classification"),
        table_name="article_stock_links",
    )
    op.drop_index(op.f("ix_article_stock_links_article_id"), table_name="article_stock_links")
    op.drop_table("article_stock_links")
    op.drop_index(op.f("ix_article_contents_id"), table_name="article_contents")
    op.drop_index(op.f("ix_article_contents_content_hash"), table_name="article_contents")
    op.drop_table("article_contents")
    op.drop_index(op.f("ix_articles_source_id"), table_name="articles")
    op.drop_index(op.f("ix_articles_id"), table_name="articles")
    op.drop_index(op.f("ix_articles_data_classification"), table_name="articles")
    op.drop_table("articles")
    op.drop_index(op.f("ix_openai_audit_logs_task_type"), table_name="openai_audit_logs")
    op.drop_index(op.f("ix_openai_audit_logs_id"), table_name="openai_audit_logs")
    op.drop_index(
        op.f("ix_openai_audit_logs_data_classification"),
        table_name="openai_audit_logs",
    )
    op.drop_table("openai_audit_logs")
    op.drop_index(op.f("ix_sources_id"), table_name="sources")
    op.drop_index(op.f("ix_sources_data_classification"), table_name="sources")
    op.drop_table("sources")
