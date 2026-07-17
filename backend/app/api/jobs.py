from __future__ import annotations

from time import sleep

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin, require_csrf
from app.core.database import get_db, get_sessionmaker
from app.models.auth import AdminAccount
from app.models.jobs import Job
from app.schemas.jobs import JobListResponse, JobResponse, SampleJobRequest
from app.services.jobs import (
    create_job,
    list_job_events,
    list_jobs,
    serialize_event,
    serialize_job,
    update_job_status,
)
from app.tasks.jobs import run_sample_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse)
def get_jobs(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
) -> JobListResponse:
    return JobListResponse(jobs=[serialize_job(job) for job in list_jobs(db, limit=limit)])


@router.post("/sample", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
def create_sample_job(
    payload: SampleJobRequest,
    admin: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = create_job(
        db,
        job_type="sample",
        message="Sample job queued",
        payload=payload.model_dump(),
        created_by_admin_id=admin.id,
    )
    db.commit()
    db.refresh(job)

    try:
        task_result = run_sample_job.delay(job.id, payload.steps, payload.should_fail)
    except Exception as exc:
        update_job_status(
            db,
            job,
            status="failed",
            progress_percent=0,
            message="Sample job could not be queued",
            failure_details={"error": str(exc)},
        )
        db.commit()
        db.refresh(job)
        return serialize_job(job)

    job.celery_task_id = task_result.id
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return serialize_job(job)


@router.get("/{job_id}/events")
def stream_job_events(
    job_id: int,
    _: AdminAccount = Depends(get_current_admin),
) -> StreamingResponse:
    session_factory = get_sessionmaker()

    def event_stream():
        last_seen_id = 0
        idle_polls = 0
        max_idle_polls = 300
        while idle_polls < max_idle_polls:
            with session_factory() as db:
                job = db.get(Job, job_id)
                if job is None:
                    yield "event: error\ndata: {\"message\":\"Job not found\"}\n\n"
                    return

                events = list_job_events(db, job_id, after_id=last_seen_id)
                for event in events:
                    last_seen_id = event.id
                    idle_polls = 0
                    data = serialize_event(event).model_dump_json()
                    yield f"id: {event.id}\nevent: job\ndata: {data}\n\n"

                if job.status in {"succeeded", "failed"} and not events:
                    return

            idle_polls += 1
            sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
