from __future__ import annotations

import json

from app.core.celery_app import celery_app
from app.core.database import get_sessionmaker
from app.models.jobs import Job
from app.models.research import Article
from app.services.articles import analyze_article, ingest_feed
from app.services.jobs import update_job_status
from app.services.market_data import list_watchlist_entries
from app.services.openai_analysis import OpenAIAnalysisError
from app.services.recommendations import generate_recommendation


def run_article_ingest_body(job_id: int) -> None:
    session_factory = get_sessionmaker()
    with session_factory() as db:
        job = db.get(Job, job_id)
        if job is None:
            return
        try:
            payload = json.loads(job.payload_json or "{}")
            update_job_status(
                db,
                job,
                status="running",
                progress_percent=10,
                message="Ingesting configured RSS source",
            )
            db.commit()

            articles, skipped = ingest_feed(
                db,
                source_name=str(payload.get("source_name") or "Configured RSS Source"),
                source_url=str(payload.get("source_url") or ""),
                feed_xml=payload.get("feed_xml"),
                data_classification=str(payload.get("data_classification") or "PRODUCTION"),
            )
            update_job_status(
                db,
                job,
                status="succeeded",
                progress_percent=100,
                message=f"Ingested {len(articles)} articles; skipped {len(skipped)}",
            )
            db.commit()
        except Exception as exc:
            job = db.get(Job, job_id)
            if job is None:
                return
            update_job_status(
                db,
                job,
                status="failed",
                progress_percent=job.progress_percent,
                message="Article ingestion failed",
                failure_details={"error": str(exc)},
            )
            db.commit()


def run_article_analysis_body(job_id: int, article_id: int, *, use_mock: bool = False) -> None:
    session_factory = get_sessionmaker()
    with session_factory() as db:
        job = db.get(Job, job_id)
        if job is None:
            return
        try:
            article = db.get(Article, article_id)
            if article is None:
                raise ValueError("Article not found")
            update_job_status(
                db,
                job,
                status="running",
                progress_percent=20,
                message=f"Analyzing article {article_id}",
            )
            db.commit()

            analyze_article(db, article=article, use_mock=use_mock)
            update_job_status(
                db,
                job,
                status="succeeded",
                progress_percent=100,
                message=f"Analyzed article {article_id}",
            )
            db.commit()
        except (OpenAIAnalysisError, ValueError) as exc:
            job = db.get(Job, job_id)
            if job is None:
                return
            update_job_status(
                db,
                job,
                status="failed",
                progress_percent=job.progress_percent,
                message="Article analysis failed",
                failure_details={"error": str(exc)},
            )
            db.commit()


def run_recommendation_generation_body(
    job_id: int,
    *,
    symbol: str | None = None,
    use_mock: bool = False,
) -> None:
    session_factory = get_sessionmaker()
    with session_factory() as db:
        job = db.get(Job, job_id)
        if job is None:
            return
        try:
            symbols = [symbol] if symbol else [entry.stock.symbol for entry in list_watchlist_entries(db)]
            if not symbols:
                update_job_status(
                    db,
                    job,
                    status="succeeded",
                    progress_percent=100,
                    message="No watchlist symbols available for recommendation generation",
                )
                db.commit()
                return

            update_job_status(
                db,
                job,
                status="running",
                progress_percent=10,
                message=f"Generating recommendations for {len(symbols)} symbols",
            )
            db.commit()

            generated = 0
            for index, current_symbol in enumerate(symbols, start=1):
                generate_recommendation(db, symbol=current_symbol, use_mock=use_mock)
                generated += 1
                update_job_status(
                    db,
                    job,
                    status="running",
                    progress_percent=int((index / len(symbols)) * 100),
                    message=f"Generated recommendation for {current_symbol}",
                )
                db.commit()

            update_job_status(
                db,
                job,
                status="succeeded",
                progress_percent=100,
                message=f"Generated {generated} recommendations",
            )
            db.commit()
        except Exception as exc:
            job = db.get(Job, job_id)
            if job is None:
                return
            update_job_status(
                db,
                job,
                status="failed",
                progress_percent=job.progress_percent,
                message="Recommendation generation failed",
                failure_details={"error": str(exc)},
            )
            db.commit()


@celery_app.task(name="articles.ingest")
def run_article_ingest(job_id: int) -> None:
    run_article_ingest_body(job_id)


@celery_app.task(name="articles.analyze")
def run_article_analysis(job_id: int, article_id: int, use_mock: bool = False) -> None:
    run_article_analysis_body(job_id, article_id, use_mock=use_mock)


@celery_app.task(name="recommendations.generate")
def run_recommendation_generation(
    job_id: int,
    symbol: str | None = None,
    use_mock: bool = False,
) -> None:
    run_recommendation_generation_body(job_id, symbol=symbol, use_mock=use_mock)
