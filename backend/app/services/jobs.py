from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.models.jobs import Job, JobEvent
from app.schemas.jobs import JobEventResponse, JobResponse
from app.services.audit import audit, redact_details

TERMINAL_STATUSES = {"succeeded", "failed"}
VALID_STATUSES = {"queued", "running", *TERMINAL_STATUSES}


def _dumps(value: dict[str, Any] | None) -> str:
    return json.dumps(redact_details(value or {}))


def _loads(value: str | None) -> dict[str, Any] | None:
    if not value:
        return None
    loaded = json.loads(value)
    if isinstance(loaded, dict):
        return loaded
    return {"value": loaded}


def serialize_job(job: Job) -> JobResponse:
    return JobResponse(
        id=job.id,
        type=job.type,
        status=job.status,  # type: ignore[arg-type]
        progress_percent=job.progress_percent,
        message=job.message,
        related_entity_type=job.related_entity_type,
        related_entity_id=job.related_entity_id,
        celery_task_id=job.celery_task_id,
        failure_details=_loads(job.failure_details_json),
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        updated_at=job.updated_at,
    )


def serialize_event(event: JobEvent) -> JobEventResponse:
    return JobEventResponse(
        id=event.id,
        job_id=event.job_id,
        event_type=event.event_type,
        status=event.status,  # type: ignore[arg-type]
        progress_percent=event.progress_percent,
        message=event.message,
        details=_loads(event.details_json) or {},
        created_at=event.created_at,
    )


def create_job(
    db: Session,
    *,
    job_type: str,
    message: str = "Queued",
    payload: dict[str, Any] | None = None,
    created_by_admin_id: int | None = None,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
) -> Job:
    job = Job(
        type=job_type,
        status="queued",
        progress_percent=0,
        message=message,
        payload_json=_dumps(payload),
        created_by_admin_id=created_by_admin_id,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
    )
    db.add(job)
    db.flush()
    add_job_event(db, job, event_type="queued", message=message, details=payload)
    audit(
        db,
        actor_type="admin" if created_by_admin_id else "system",
        action="job.create",
        entity_type="job",
        entity_id=str(job.id),
        details={"type": job_type},
    )
    return job


def add_job_event(
    db: Session,
    job: Job,
    *,
    event_type: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JobEvent:
    event = JobEvent(
        job_id=job.id,
        event_type=event_type,
        status=job.status,
        progress_percent=job.progress_percent,
        message=message,
        details_json=_dumps(details),
    )
    db.add(event)
    return event


def update_job_status(
    db: Session,
    job: Job,
    *,
    status: str,
    progress_percent: int | None = None,
    message: str | None = None,
    failure_details: dict[str, Any] | None = None,
) -> Job:
    if status not in VALID_STATUSES:
        raise ValueError(f"Unsupported job status: {status}")

    now = utc_now()
    job.status = status
    if progress_percent is not None:
        job.progress_percent = max(0, min(100, progress_percent))
    if message is not None:
        job.message = message
    if status == "running" and job.started_at is None:
        job.started_at = now
    if status in TERMINAL_STATUSES:
        job.completed_at = now
    if failure_details is not None:
        job.failure_details_json = _dumps(failure_details)
    job.updated_at = now

    add_job_event(
        db,
        job,
        event_type=status,
        message=job.message,
        details=failure_details if status == "failed" else None,
    )
    if status in TERMINAL_STATUSES:
        audit(
            db,
            actor_type="system",
            action=f"job.{status}",
            entity_type="job",
            entity_id=str(job.id),
            details={"type": job.type},
        )
    return job


def list_jobs(db: Session, *, limit: int = 50) -> list[Job]:
    return list(db.scalars(select(Job).order_by(Job.created_at.desc(), Job.id.desc()).limit(limit)))


def list_job_events(db: Session, job_id: int, *, after_id: int = 0) -> list[JobEvent]:
    return list(
        db.scalars(
            select(JobEvent)
            .where(JobEvent.job_id == job_id, JobEvent.id > after_id)
            .order_by(JobEvent.id.asc())
        )
    )
