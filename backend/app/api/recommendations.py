from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin, require_csrf
from app.core.database import get_db
from app.models.auth import AdminAccount
from app.models.research import Alert, Recommendation
from app.schemas.jobs import JobResponse
from app.schemas.research import (
    AlertListResponse,
    AlertResponse,
    RecommendationDecisionRequest,
    RecommendationDecisionResponse,
    RecommendationGenerateRequest,
    RecommendationListResponse,
    RecommendationResponse,
)
from app.services.audit import audit
from app.services.jobs import create_job, serialize_job, update_job_status
from app.services.recommendations import (
    acknowledge_alert,
    list_alerts,
    list_recommendations,
    record_recommendation_decision,
    serialize_alert,
    serialize_decision,
    serialize_recommendation,
)
from app.tasks.research import run_recommendation_generation

recommendations_router = APIRouter(prefix="/recommendations", tags=["recommendations"])
alerts_router = APIRouter(prefix="/alerts", tags=["alerts"])


@recommendations_router.get("", response_model=RecommendationListResponse)
def get_recommendations(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    include_test: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
) -> RecommendationListResponse:
    return RecommendationListResponse(
        recommendations=[
            serialize_recommendation(item)
            for item in list_recommendations(db, include_test=include_test, limit=limit)
        ]
    )


@recommendations_router.get("/{recommendation_id}", response_model=RecommendationResponse)
def get_recommendation(
    recommendation_id: int,
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    recommendation = db.get(Recommendation, recommendation_id)
    if recommendation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found",
        )
    return serialize_recommendation(recommendation)


@recommendations_router.post(
    "/generate",
    response_model=JobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def generate_recommendations(
    payload: RecommendationGenerateRequest,
    admin: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = create_job(
        db,
        job_type="recommendation_generation",
        message="Recommendation generation queued",
        payload=payload.model_dump(),
        created_by_admin_id=admin.id,
        related_entity_type="stock" if payload.symbol else None,
        related_entity_id=payload.symbol,
    )
    db.commit()
    db.refresh(job)

    try:
        task_result = run_recommendation_generation.delay(job.id, payload.symbol, payload.use_mock)
    except Exception as exc:
        update_job_status(
            db,
            job,
            status="failed",
            progress_percent=0,
            message="Recommendation generation could not be queued",
            failure_details={"error": str(exc)},
        )
        db.commit()
        db.refresh(job)
        return serialize_job(job)

    job.celery_task_id = task_result.id
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@recommendations_router.post(
    "/{recommendation_id}/decision",
    response_model=RecommendationDecisionResponse,
    status_code=status.HTTP_201_CREATED,
)
def decide_recommendation(
    recommendation_id: int,
    payload: RecommendationDecisionRequest,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> RecommendationDecisionResponse:
    recommendation = db.get(Recommendation, recommendation_id)
    if recommendation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found",
        )
    decision = record_recommendation_decision(
        db,
        recommendation=recommendation,
        decision=payload.decision,
        notes=payload.notes,
    )
    audit(
        db,
        actor_type="admin",
        action="recommendation.decision",
        entity_type="recommendation",
        entity_id=str(recommendation_id),
        details={"decision": payload.decision},
    )
    db.commit()
    db.refresh(decision)
    return serialize_decision(decision)


@alerts_router.get("", response_model=AlertListResponse)
def get_alerts(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    include_test: bool = False,
    limit: int = Query(default=100, ge=1, le=200),
) -> AlertListResponse:
    return AlertListResponse(
        alerts=[serialize_alert(alert) for alert in list_alerts(db, include_test=include_test, limit=limit)]
    )


@alerts_router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
def acknowledge_alert_endpoint(
    alert_id: int,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> AlertResponse:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    acknowledge_alert(db, alert=alert)
    audit(
        db,
        actor_type="admin",
        action="alert.acknowledge",
        entity_type="alert",
        entity_id=str(alert_id),
    )
    db.commit()
    db.refresh(alert)
    return serialize_alert(alert)
