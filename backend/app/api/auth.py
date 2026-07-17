from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_admin, require_csrf
from app.core.cookies import CSRF_COOKIE, SESSION_COOKIE
from app.core.crypto import hash_token, new_token, session_expiry, verify_password
from app.core.database import get_db
from app.core.time import utc_now
from app.models.auth import AdminAccount, AdminSession
from app.schemas.auth import LoginRequest, LoginResponse, UserResponse
from app.services.audit import audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:
    admin = db.scalar(select(AdminAccount).where(AdminAccount.username == payload.username))
    if admin is None or not admin.is_active or not verify_password(payload.password, admin.password_hash):
        audit(db, actor_type="anonymous", action="auth.login_failed", details={"username": payload.username})
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    session_token = new_token()
    csrf_token = new_token()
    admin_session = AdminSession(
        admin_account_id=admin.id,
        token_hash=hash_token(session_token),
        csrf_token_hash=hash_token(csrf_token),
        expires_at=session_expiry(),
        user_agent=request.headers.get("user-agent"),
    )
    admin.last_login_at = utc_now()
    db.add(admin_session)
    audit(db, actor_type="admin", action="auth.login", entity_type="admin_account", entity_id=str(admin.id))
    db.commit()

    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=7 * 24 * 60 * 60,
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        httponly=False,
        samesite="lax",
        secure=False,
        max_age=7 * 24 * 60 * 60,
    )
    return LoginResponse(authenticated=True, username=admin.username, csrf_token=csrf_token)


@router.post("/logout")
def logout(
    response: Response,
    admin_session: AdminSession = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    admin_session.revoked_at = utc_now()
    audit(
        db,
        actor_type="admin",
        action="auth.logout",
        entity_type="admin_session",
        entity_id=str(admin_session.id),
    )
    db.commit()
    response.delete_cookie(SESSION_COOKIE)
    response.delete_cookie(CSRF_COOKIE)
    return {"ok": True}


@router.get("/me", response_model=UserResponse)
def me(admin: AdminAccount | None = Depends(get_optional_admin)) -> UserResponse:
    if admin is None:
        return UserResponse(authenticated=False, username="")
    return UserResponse(authenticated=True, username=admin.username)
