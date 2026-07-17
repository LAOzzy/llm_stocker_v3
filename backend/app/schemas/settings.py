from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SettingItem(BaseModel):
    key: str
    value: Any | None = None
    is_secret: bool
    is_configured: bool
    display_value: str | None = None


class SettingsResponse(BaseModel):
    settings: list[SettingItem]


class SettingsPatchRequest(BaseModel):
    settings: dict[str, Any] = Field(default_factory=dict)


class ValidationRequest(BaseModel):
    check_connection: bool = False


class ValidationResponse(BaseModel):
    status: str
    message: str
    connection_checked: bool = False


class OpenAIModelsResponse(BaseModel):
    models: list[str]
    selected_model: str | None = None
    source: str

