"""SQLAlchemy models are registered here as they are added."""

from app.models.auth import AdminAccount, AdminSession
from app.models.jobs import Job, JobEvent
from app.models.market_data import DailyPrice, Stock, WatchlistSymbol
from app.models.research import (
    Alert,
    Article,
    ArticleContent,
    ArticleStockLink,
    OpenAIAuditLog,
    Recommendation,
    RecommendationDecision,
    RecommendationInput,
    Source,
)
from app.models.settings import AppSetting, AuditLog

__all__ = [
    "AdminAccount",
    "AdminSession",
    "Alert",
    "AppSetting",
    "Article",
    "ArticleContent",
    "ArticleStockLink",
    "AuditLog",
    "DailyPrice",
    "Job",
    "JobEvent",
    "OpenAIAuditLog",
    "Recommendation",
    "RecommendationDecision",
    "RecommendationInput",
    "Source",
    "Stock",
    "WatchlistSymbol",
]
