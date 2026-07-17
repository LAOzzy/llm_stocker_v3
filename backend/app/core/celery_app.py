from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "llm_stocker_v3",
    broker=settings.redis_url,
    backend=settings.redis_result_backend,
    include=["app.tasks.jobs", "app.tasks.market_data", "app.tasks.research"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone=settings.default_timezone,
    enable_utc=True,
)


@celery_app.task(name="health.ping")
def ping() -> str:
    return "pong"
