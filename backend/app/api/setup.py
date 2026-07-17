from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.crypto import hash_password
from app.models.auth import AdminAccount
from app.schemas.setup import SetupCompleteRequest, SetupStatusResponse
from app.services.audit import audit
from app.services.settings import required_settings_configured, upsert_setting

router = APIRouter(prefix="/setup", tags=["setup"])


def _admin_configured(db: Session) -> bool:
    return bool(db.scalar(select(func.count(AdminAccount.id))))


@router.get("/status", response_model=SetupStatusResponse)
def setup_status(db: Session = Depends(get_db)) -> SetupStatusResponse:
    admin_configured = _admin_configured(db)
    settings_configured = required_settings_configured(db)
    return SetupStatusResponse(
        setup_required=not (admin_configured and settings_configured),
        admin_configured=admin_configured,
        required_settings_configured=settings_configured,
    )


@router.post("/complete", response_model=SetupStatusResponse, status_code=status.HTTP_201_CREATED)
def complete_setup(payload: SetupCompleteRequest, db: Session = Depends(get_db)) -> SetupStatusResponse:
    if _admin_configured(db):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Setup is already complete")

    admin = AdminAccount(
        username=payload.admin.username,
        password_hash=hash_password(payload.admin.password),
    )
    db.add(admin)

    settings = {
        "mariadb.host": payload.mariadb.host,
        "mariadb.port": payload.mariadb.port,
        "mariadb.database": payload.mariadb.database,
        "mariadb.user": payload.mariadb.user,
        "mariadb.password": payload.mariadb.password,
        "alpaca.api_key": payload.alpaca.api_key,
        "alpaca.secret_key": payload.alpaca.secret_key,
        "alpaca.base_url": payload.alpaca.base_url,
        "openai.api_key": payload.openai.api_key,
        "openai.default_model": payload.openai.default_model,
        "alerts.basic_threshold": payload.alerts.basic_threshold,
    }
    for key, value in settings.items():
        upsert_setting(db, key, value)

    audit(db, actor_type="system", action="setup.complete", entity_type="admin_account")
    db.commit()

    return SetupStatusResponse(
        setup_required=False,
        admin_configured=True,
        required_settings_configured=True,
    )

