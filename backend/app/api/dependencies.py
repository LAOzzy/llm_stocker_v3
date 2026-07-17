from __future__ import annotations

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.cookies import SESSION_COOKIE
from app.core.crypto import hash_token
from app.core.database import get_db
from app.core.time import utc_now
from app.models.auth import AdminAccount, AdminSession


def get_current_session(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
) -> AdminSession:
    if not session_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    token_hash = hash_token(session_token)
    admin_session = db.scalar(
        select(AdminSession)
        .join(AdminAccount)
        .where(
            AdminSession.token_hash == token_hash,
            AdminSession.revoked_at.is_(None),
            AdminSession.expires_at > utc_now(),
            AdminAccount.is_active.is_(True),
        )
    )
    if admin_session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return admin_session


def get_current_admin(
    admin_session: AdminSession = Depends(get_current_session),
) -> AdminAccount:
    return admin_session.admin_account


def get_optional_admin(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
) -> AdminAccount | None:
    if not session_token:
        return None

    token_hash = hash_token(session_token)
    admin_session = db.scalar(
        select(AdminSession)
        .join(AdminAccount)
        .where(
            AdminSession.token_hash == token_hash,
            AdminSession.revoked_at.is_(None),
            AdminSession.expires_at > utc_now(),
            AdminAccount.is_active.is_(True),
        )
    )
    if admin_session is None:
        return None
    return admin_session.admin_account


def require_csrf(
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    admin_session: AdminSession = Depends(get_current_session),
) -> AdminSession:
    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        if not x_csrf_token or hash_token(x_csrf_token) != admin_session.csrf_token_hash:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token missing")
    return admin_session
