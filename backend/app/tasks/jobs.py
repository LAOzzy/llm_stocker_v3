from __future__ import annotations

from time import sleep

from app.core.celery_app import celery_app
from app.core.database import get_sessionmaker
from app.models.jobs import Job
from app.services.jobs import update_job_status


def run_sample_job_body(
    job_id: int,
    *,
    steps: int,
    should_fail: bool = False,
    sleep_seconds: float = 0.25,
) -> None:
    session_factory = get_sessionmaker()
    with session_factory() as db:
        job = db.get(Job, job_id)
        if job is None:
            return
        update_job_status(db, job, status="running", progress_percent=0, message="Starting sample job")
        db.commit()

        for step in range(1, steps + 1):
            if sleep_seconds > 0:
                sleep(sleep_seconds)
            job = db.get(Job, job_id)
            if job is None:
                return
            percent = int((step / steps) * 100)
            update_job_status(
                db,
                job,
                status="running",
                progress_percent=percent if not should_fail else min(percent, 90),
                message=f"Sample job step {step} of {steps}",
            )
            db.commit()

        job = db.get(Job, job_id)
        if job is None:
            return
        if should_fail:
            update_job_status(
                db,
                job,
                status="failed",
                progress_percent=90,
                message="Sample job failed by request",
                failure_details={"reason": "Requested failure for job infrastructure test"},
            )
        else:
            update_job_status(
                db,
                job,
                status="succeeded",
                progress_percent=100,
                message="Sample job completed",
            )
        db.commit()


@celery_app.task(name="jobs.sample")
def run_sample_job(job_id: int, steps: int = 3, should_fail: bool = False) -> None:
    run_sample_job_body(job_id, steps=steps, should_fail=should_fail)
