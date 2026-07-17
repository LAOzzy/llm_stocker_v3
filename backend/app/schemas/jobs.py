from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

JobStatus = Literal["queued", "running", "succeeded", "failed"]


class JobResponse(BaseModel):
    id: int
    type: str
    status: JobStatus
    progress_percent: int
    message: str
    related_entity_type: str | None = None
    related_entity_id: str | None = None
    celery_task_id: str | None = None
    failure_details: dict | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime


class JobListResponse(BaseModel):
    jobs: list[JobResponse]


class JobEventResponse(BaseModel):
    id: int
    job_id: int
    event_type: str
    status: JobStatus
    progress_percent: int
    message: str
    details: dict = Field(default_factory=dict)
    created_at: datetime


class SampleJobRequest(BaseModel):
    steps: int = Field(default=3, ge=1, le=10)
    should_fail: bool = False

