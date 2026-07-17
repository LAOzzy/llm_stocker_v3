from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.core.database import get_db
from app.models.auth import AdminAccount
from app.models.settings import AuditLog
from app.schemas.research import (
    AuditEventListResponse,
    AuditEventResponse,
    OpenAIAuditListResponse,
    OpenAIAuditResponse,
)
from app.services.articles import openai_audit_to_dict
from app.services.recommendations import openai_audit_rows

router = APIRouter(tags=["audit"])


@router.get("/audit", response_model=AuditEventListResponse)
def get_audit_events(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
) -> AuditEventListResponse:
    rows = list(
        db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit))
    )
    events: list[AuditEventResponse] = []
    for row in rows:
        try:
            details = json.loads(row.details_json or "{}")
        except json.JSONDecodeError:
            details = {}
        events.append(
            AuditEventResponse(
                id=row.id,
                actor_type=row.actor_type,
                action=row.action,
                entity_type=row.entity_type,
                entity_id=row.entity_id,
                details=details if isinstance(details, dict) else {"value": details},
                created_at=row.created_at,
            )
        )
    return AuditEventListResponse(audit_logs=events)


@router.get("/openai-audit", response_model=OpenAIAuditListResponse)
def get_openai_audit(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
) -> OpenAIAuditListResponse:
    return OpenAIAuditListResponse(
        audit_logs=[
            OpenAIAuditResponse(**openai_audit_to_dict(row))
            for row in openai_audit_rows(db, limit=limit)
        ]
    )
