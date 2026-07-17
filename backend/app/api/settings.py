from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin, require_csrf
from app.core.database import get_db
from app.models.auth import AdminAccount
from app.schemas.settings import (
    OpenAIModelsResponse,
    SettingItem,
    SettingsPatchRequest,
    SettingsResponse,
    ValidationRequest,
    ValidationResponse,
)
from app.services.audit import audit
from app.services.settings import (
    SECRET_SETTING_KEYS,
    decode_setting,
    get_setting_value,
    list_settings,
    mask_secret,
    upsert_setting,
)

router = APIRouter(prefix="/settings", tags=["settings"])


def _setting_item(setting) -> SettingItem:
    if setting.is_secret:
        value = decode_setting(setting)
        return SettingItem(
            key=setting.key,
            value=None,
            is_secret=True,
            is_configured=value not in (None, ""),
            display_value=mask_secret(value),
        )
    value = decode_setting(setting)
    return SettingItem(
        key=setting.key,
        value=value,
        is_secret=False,
        is_configured=value not in (None, ""),
        display_value=str(value) if value is not None else "",
    )


@router.get("", response_model=SettingsResponse)
def get_settings(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> SettingsResponse:
    return SettingsResponse(settings=[_setting_item(setting) for setting in list_settings(db)])


@router.patch("", response_model=SettingsResponse)
def patch_settings(
    payload: SettingsPatchRequest,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> SettingsResponse:
    for key, value in payload.settings.items():
        if key in SECRET_SETTING_KEYS and value in (None, "", "********"):
            continue
        upsert_setting(db, key, value)

    audit(
        db,
        actor_type="admin",
        action="settings.update",
        entity_type="settings",
        details={"keys": sorted(payload.settings.keys())},
    )
    db.commit()
    return SettingsResponse(settings=[_setting_item(setting) for setting in list_settings(db)])


def _require_values(values: dict[str, Any], names: list[str]) -> None:
    missing = [name for name in names if values.get(name) in (None, "")]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing required settings: {', '.join(missing)}",
        )


@router.post("/test-mariadb", response_model=ValidationResponse)
def test_mariadb(
    payload: ValidationRequest,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ValidationResponse:
    values = {
        "host": get_setting_value(db, "mariadb.host"),
        "port": get_setting_value(db, "mariadb.port"),
        "database": get_setting_value(db, "mariadb.database"),
        "user": get_setting_value(db, "mariadb.user"),
        "password": get_setting_value(db, "mariadb.password"),
    }
    _require_values(values, ["host", "port", "database", "user", "password"])
    if not payload.check_connection:
        return ValidationResponse(
            status="ok",
            message="MariaDB settings are present. Connection check was skipped.",
            connection_checked=False,
        )

    from urllib.parse import quote_plus

    database_url = (
        f"mysql+pymysql://{quote_plus(str(values['user']))}:{quote_plus(str(values['password']))}@"
        f"{values['host']}:{values['port']}/{values['database']}"
    )
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect():
            pass
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MariaDB connection failed",
        ) from exc
    return ValidationResponse(
        status="ok", message="MariaDB connection succeeded.", connection_checked=True
    )


@router.post("/test-alpaca", response_model=ValidationResponse)
def test_alpaca(
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ValidationResponse:
    _require_values(
        {
            "api_key": get_setting_value(db, "alpaca.api_key"),
            "secret_key": get_setting_value(db, "alpaca.secret_key"),
        },
        ["api_key", "secret_key"],
    )
    return ValidationResponse(
        status="ok",
        message="Alpaca credentials are configured. Live API call is deferred.",
        connection_checked=False,
    )


@router.post("/test-openai", response_model=ValidationResponse)
def test_openai(
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ValidationResponse:
    _require_values(
        {
            "api_key": get_setting_value(db, "openai.api_key"),
            "default_model": get_setting_value(db, "openai.default_model"),
        },
        ["api_key", "default_model"],
    )
    return ValidationResponse(
        status="ok",
        message="OpenAI settings are configured. Live API call is deferred.",
        connection_checked=False,
    )


@router.get("/openai/models", response_model=OpenAIModelsResponse)
def openai_models(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> OpenAIModelsResponse:
    selected_model = get_setting_value(db, "openai.default_model")
    models = [selected_model] if selected_model else []
    fallback_models = ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini"]
    for model in fallback_models:
        if model not in models:
            models.append(model)
    return OpenAIModelsResponse(models=models, selected_model=selected_model, source="configured")

