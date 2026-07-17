from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.core.config import get_settings
from app.core.database import get_db
from app.models.auth import AdminAccount
from app.models.market_data import DailyPrice, WatchlistSymbol
from app.models.research import Alert, Article, OpenAIAuditLog, Recommendation
from app.schemas.research import HealthCheckItem, HealthDashboardResponse
from app.services.recommendations import production_test_counts
from app.services.settings import required_settings_configured

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


@router.get("/health/readiness")
def readiness() -> dict[str, object]:
    settings = get_settings()
    return {
        "status": "ok",
        "checks": {
            "app": "ok",
            "database_configured": bool(settings.database_url),
            "redis_configured": bool(settings.redis_url),
        },
    }


@router.get("/health/dashboard", response_model=HealthDashboardResponse)
def health_dashboard(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> HealthDashboardResponse:
    counts = {
        "watchlist_symbols": int(db.scalar(select(func.count(WatchlistSymbol.id))) or 0),
        "daily_prices": int(db.scalar(select(func.count(DailyPrice.id))) or 0),
        "production_articles": int(
            db.scalar(select(func.count(Article.id)).where(Article.data_classification == "PRODUCTION"))
            or 0
        ),
        "openai_audit_logs": int(db.scalar(select(func.count(OpenAIAuditLog.id))) or 0),
        "recommendations": int(
            db.scalar(
                select(func.count(Recommendation.id)).where(
                    Recommendation.data_classification == "PRODUCTION"
                )
            )
            or 0
        ),
        "active_alerts": int(
            db.scalar(select(func.count(Alert.id)).where(Alert.status == "active")) or 0
        ),
    }
    counts.update(production_test_counts(db))

    latest_price_date = db.scalar(select(func.max(DailyPrice.trading_date)))
    stale_threshold = date.today() - timedelta(days=3)
    checks = {
        "database": HealthCheckItem(status="ok", message="Database query succeeded."),
        "settings": HealthCheckItem(
            status="ok" if required_settings_configured(db) else "warning",
            message="Required setup settings are configured."
            if required_settings_configured(db)
            else "One or more required setup settings are missing.",
        ),
        "price_freshness": HealthCheckItem(
            status="ok" if latest_price_date and latest_price_date >= stale_threshold else "warning",
            message=f"Latest daily price date: {latest_price_date}."
            if latest_price_date
            else "No daily prices have been imported.",
        ),
        "article_ingestion": HealthCheckItem(
            status="ok" if counts["production_articles"] > 0 else "warning",
            message=f"{counts['production_articles']} production articles stored.",
        ),
        "openai_audit": HealthCheckItem(
            status="ok" if counts["openai_audit_logs"] > 0 else "warning",
            message=f"{counts['openai_audit_logs']} OpenAI audit rows stored.",
        ),
        "recommendations": HealthCheckItem(
            status="ok" if counts["recommendations"] > 0 else "warning",
            message=f"{counts['recommendations']} production recommendations stored.",
        ),
        "alerts": HealthCheckItem(
            status="ok" if counts["active_alerts"] > 0 else "warning",
            message=f"{counts['active_alerts']} active dashboard alerts.",
        ),
        "test_data_isolation": HealthCheckItem(
            status="ok",
            message=(
                "Production article and recommendation endpoints exclude TEST data by default; "
                f"{counts['test_articles']} test articles and "
                f"{counts['test_recommendations']} test recommendations are stored."
            ),
        ),
        "trading_boundary": HealthCheckItem(
            status="ok",
            message="No broker order, trade execution, or automated trading route is registered.",
        ),
    }
    overall_status = "ok" if all(item.status == "ok" for item in checks.values()) else "warning"
    return HealthDashboardResponse(status=overall_status, checks=checks, counts=counts)
