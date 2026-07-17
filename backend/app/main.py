from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.articles import router as articles_router
from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.jobs import router as jobs_router
from app.api.market_data import prices_router, stocks_router, watchlist_router
from app.api.recommendations import alerts_router, recommendations_router
from app.api.settings import router as settings_router
from app.api.setup import router as setup_router
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_base_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix="/api")
    app.include_router(setup_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(settings_router, prefix="/api")
    app.include_router(jobs_router, prefix="/api")
    app.include_router(stocks_router, prefix="/api")
    app.include_router(watchlist_router, prefix="/api")
    app.include_router(prices_router, prefix="/api")
    app.include_router(articles_router, prefix="/api")
    app.include_router(recommendations_router, prefix="/api")
    app.include_router(alerts_router, prefix="/api")
    app.include_router(audit_router, prefix="/api")

    return app


app = create_app()
