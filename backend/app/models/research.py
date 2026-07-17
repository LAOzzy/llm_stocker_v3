from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.time import utc_now


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="rss", nullable=False)
    url: Mapped[str] = mapped_column(String(1024), unique=True, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    data_classification: Mapped[str] = mapped_column(
        String(40), default="PRODUCTION", index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, onupdate=utc_now, nullable=False
    )

    articles: Mapped[list[Article]] = relationship(back_populates="source")


class Article(Base):
    __tablename__ = "articles"
    __table_args__ = (
        UniqueConstraint(
            "canonical_url",
            "data_classification",
            name="uq_articles_canonical_url_classification",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True, nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    analysis_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    openai_audit_id: Mapped[int | None] = mapped_column(
        ForeignKey("openai_audit_logs.id"), nullable=True
    )
    data_classification: Mapped[str] = mapped_column(
        String(40), default="PRODUCTION", index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, onupdate=utc_now, nullable=False
    )

    source: Mapped[Source] = relationship(back_populates="articles")
    content: Mapped[ArticleContent | None] = relationship(
        back_populates="article", cascade="all, delete-orphan", uselist=False
    )
    links: Mapped[list[ArticleStockLink]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )
    openai_audit: Mapped[OpenAIAuditLog | None] = relationship(foreign_keys=[openai_audit_id])


class ArticleContent(Base):
    __tablename__ = "article_contents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), unique=True, nullable=False)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    compression_method: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    article: Mapped[Article] = relationship(back_populates="content")


class ArticleStockLink(Base):
    __tablename__ = "article_stock_links"
    __table_args__ = (
        UniqueConstraint("article_id", "symbol", name="uq_article_stock_links_article_symbol"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), index=True, nullable=False)
    stock_id: Mapped[int | None] = mapped_column(ForeignKey("stocks.id"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(80), default="mentioned", nullable=False)
    sentiment_score: Mapped[int] = mapped_column(Integer, nullable=False)
    impact_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_score: Mapped[int] = mapped_column(Integer, nullable=False)
    reasoning_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    openai_audit_id: Mapped[int | None] = mapped_column(
        ForeignKey("openai_audit_logs.id"), nullable=True
    )
    data_classification: Mapped[str] = mapped_column(
        String(40), default="PRODUCTION", index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, onupdate=utc_now, nullable=False
    )

    article: Mapped[Article] = relationship(back_populates="links")
    openai_audit: Mapped[OpenAIAuditLog | None] = relationship(foreign_keys=[openai_audit_id])


class OpenAIAuditLog(Base):
    __tablename__ = "openai_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    task_type: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt_ref: Mapped[str] = mapped_column(String(160), nullable=False)
    response_ref: Mapped[str] = mapped_column(String(160), nullable=False)
    parsed_result_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    related_entity_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    related_entity_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    data_classification: Mapped[str] = mapped_column(
        String(40), default="PRODUCTION", index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    stock_id: Mapped[int | None] = mapped_column(ForeignKey("stocks.id"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    profile: Mapped[str] = mapped_column(String(40), default="balanced", nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    openai_audit_id: Mapped[int | None] = mapped_column(
        ForeignKey("openai_audit_logs.id"), nullable=True
    )
    data_classification: Mapped[str] = mapped_column(
        String(40), default="PRODUCTION", index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    inputs: Mapped[list[RecommendationInput]] = relationship(
        back_populates="recommendation", cascade="all, delete-orphan"
    )
    decisions: Mapped[list[RecommendationDecision]] = relationship(
        back_populates="recommendation", cascade="all, delete-orphan"
    )
    openai_audit: Mapped[OpenAIAuditLog | None] = relationship(foreign_keys=[openai_audit_id])


class RecommendationInput(Base):
    __tablename__ = "recommendation_inputs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendations.id"), index=True, nullable=False
    )
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(120), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    recommendation: Mapped[Recommendation] = relationship(back_populates="inputs")


class RecommendationDecision(Base):
    __tablename__ = "recommendation_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendations.id"), index=True, nullable=False
    )
    decision: Mapped[str] = mapped_column(String(40), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    recommendation: Mapped[Recommendation] = relationship(back_populates="decisions")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    severity: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    symbol: Mapped[str | None] = mapped_column(String(20), index=True, nullable=True)
    related_entity_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    related_entity_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="active", index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    data_classification: Mapped[str] = mapped_column(
        String(40), default="PRODUCTION", index=True, nullable=False
    )
