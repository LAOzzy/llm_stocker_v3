from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import decrypt_json, encrypt_json
from app.models.settings import AppSetting

SECRET_SETTING_KEYS = {
    "mariadb.password",
    "alpaca.api_key",
    "alpaca.secret_key",
    "openai.api_key",
    "smtp.password",
}

REQUIRED_SETTING_KEYS = {
    "mariadb.host",
    "mariadb.port",
    "mariadb.database",
    "mariadb.user",
    "mariadb.password",
    "alpaca.api_key",
    "alpaca.secret_key",
    "openai.api_key",
    "openai.default_model",
    "alerts.basic_threshold",
}


def is_secret_key(key: str) -> bool:
    return key in SECRET_SETTING_KEYS


def encode_setting_value(key: str, value: Any) -> str:
    if is_secret_key(key):
        return encrypt_json(value)
    return json.dumps(value)


def decode_setting(setting: AppSetting) -> Any:
    if setting.is_secret:
        return decrypt_json(setting.value_json)
    return json.loads(setting.value_json)


def mask_secret(value: Any) -> str:
    if value in (None, ""):
        return ""
    return "********"


def upsert_setting(db: Session, key: str, value: Any) -> AppSetting:
    setting = db.scalar(select(AppSetting).where(AppSetting.key == key))
    if setting is None:
        setting = AppSetting(
            key=key,
            value_json=encode_setting_value(key, value),
            is_secret=is_secret_key(key),
        )
        db.add(setting)
    else:
        setting.is_secret = is_secret_key(key)
        setting.value_json = encode_setting_value(key, value)
    return setting


def get_setting(db: Session, key: str) -> AppSetting | None:
    return db.scalar(select(AppSetting).where(AppSetting.key == key))


def get_setting_value(db: Session, key: str) -> Any | None:
    setting = get_setting(db, key)
    if setting is None:
        return None
    return decode_setting(setting)


def list_settings(db: Session) -> list[AppSetting]:
    return list(db.scalars(select(AppSetting).order_by(AppSetting.key)).all())


def required_settings_configured(db: Session) -> bool:
    keys = set(db.scalars(select(AppSetting.key)).all())
    return REQUIRED_SETTING_KEYS.issubset(keys)

