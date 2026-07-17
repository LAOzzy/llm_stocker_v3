from __future__ import annotations

from pydantic import BaseModel, Field


class AdminSetup(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=8, max_length=256)


class MariaDbSetup(BaseModel):
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(ge=1, le=65535)
    database: str = Field(min_length=1, max_length=255)
    user: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=512)


class AlpacaSetup(BaseModel):
    api_key: str = Field(min_length=1, max_length=512)
    secret_key: str = Field(min_length=1, max_length=512)
    base_url: str = Field(default="", max_length=1024)


class OpenAISetup(BaseModel):
    api_key: str = Field(min_length=1, max_length=512)
    default_model: str = Field(min_length=1, max_length=255)


class AlertSetup(BaseModel):
    basic_threshold: int = Field(default=50, ge=0, le=100)


class SetupCompleteRequest(BaseModel):
    admin: AdminSetup
    mariadb: MariaDbSetup
    alpaca: AlpacaSetup
    openai: OpenAISetup
    alerts: AlertSetup = Field(default_factory=AlertSetup)


class SetupStatusResponse(BaseModel):
    setup_required: bool
    admin_configured: bool
    required_settings_configured: bool
