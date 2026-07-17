from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin, require_csrf
from app.core.database import get_db
from app.models.auth import AdminAccount
from app.models.research import Article
from app.schemas.jobs import JobResponse
from app.schemas.research import (
    ArticleAnalyzeRequest,
    ArticleDetailResponse,
    ArticleIngestRequest,
    ArticleListResponse,
)
from app.services.articles import list_articles, serialize_article_detail
from app.services.audit import audit
from app.services.jobs import create_job, serialize_job, update_job_status
from app.tasks.research import run_article_analysis, run_article_ingest

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("", response_model=ArticleListResponse)
def get_articles(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    include_test: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
) -> ArticleListResponse:
    return list_articles(db, include_test=include_test, limit=limit)


@router.get("/{article_id}", response_model=ArticleDetailResponse)
def get_article(
    article_id: int,
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ArticleDetailResponse:
    article = db.get(Article, article_id)
    if article is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return serialize_article_detail(article)


@router.post("/ingest", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
def ingest_articles(
    payload: ArticleIngestRequest,
    admin: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = create_job(
        db,
        job_type="article_ingest",
        message="Article ingestion queued",
        payload=payload.model_dump(),
        created_by_admin_id=admin.id,
    )
    db.commit()
    db.refresh(job)

    try:
        task_result = run_article_ingest.delay(job.id)
    except Exception as exc:
        update_job_status(
            db,
            job,
            status="failed",
            progress_percent=0,
            message="Article ingestion could not be queued",
            failure_details={"error": str(exc)},
        )
        db.commit()
        db.refresh(job)
        return serialize_job(job)

    job.celery_task_id = task_result.id
    audit(
        db,
        actor_type="admin",
        action="articles.ingest",
        entity_type="job",
        entity_id=str(job.id),
        details={"data_classification": payload.data_classification},
    )
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.post("/{article_id}/analyze", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
def analyze_article_endpoint(
    article_id: int,
    payload: ArticleAnalyzeRequest,
    admin: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> JobResponse:
    article = db.get(Article, article_id)
    if article is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    if payload.use_mock and article.data_classification != "TEST":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mock analysis is allowed only for TEST articles",
        )

    job = create_job(
        db,
        job_type="article_analysis",
        message=f"Article {article_id} analysis queued",
        payload=payload.model_dump(),
        created_by_admin_id=admin.id,
        related_entity_type="article",
        related_entity_id=str(article_id),
    )
    db.commit()
    db.refresh(job)

    try:
        task_result = run_article_analysis.delay(job.id, article_id, payload.use_mock)
    except Exception as exc:
        update_job_status(
            db,
            job,
            status="failed",
            progress_percent=0,
            message="Article analysis could not be queued",
            failure_details={"error": str(exc)},
        )
        db.commit()
        db.refresh(job)
        return serialize_job(job)

    job.celery_task_id = task_result.id
    db.commit()
    db.refresh(job)
    return serialize_job(job)
