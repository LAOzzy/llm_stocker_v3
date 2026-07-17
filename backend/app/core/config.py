from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import quote_plus


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    app_env: str
    app_secret_key: str
    app_base_url: str
    frontend_base_url: str
    mariadb_host: str
    mariadb_port: int
    mariadb_database: str
    mariadb_user: str
    mariadb_password: str
    database_url_override: str
    redis_url: str
    redis_result_backend: str
    default_timezone: str

    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override

        user = quote_plus(self.mariadb_user)
        password = quote_plus(self.mariadb_password)
        return (
            f"mysql+pymysql://{user}:{password}@"
            f"{self.mariadb_host}:{self.mariadb_port}/{self.mariadb_database}"
        )


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=_env("APP_NAME", "LLM Stocker V3 API"),
        app_version=_env("APP_VERSION", "0.1.0"),
        app_env=_env("APP_ENV", "development"),
        app_secret_key=_env("APP_SECRET_KEY", "dev-insecure-change-me"),
        app_base_url=_env("APP_BASE_URL", "http://localhost:8000"),
        frontend_base_url=_env("FRONTEND_BASE_URL", "http://localhost:5173"),
        mariadb_host=_env("MARIADB_HOST", "localhost"),
        mariadb_port=int(_env("MARIADB_PORT", "3306")),
        mariadb_database=_env("MARIADB_DATABASE", "llm_stocker_v3"),
        mariadb_user=_env("MARIADB_USER", "llm_stocker"),
        mariadb_password=_env("MARIADB_PASSWORD", "change_me"),
        database_url_override=_env("DATABASE_URL"),
        redis_url=_env("REDIS_URL", "redis://localhost:6379/0"),
        redis_result_backend=_env("REDIS_RESULT_BACKEND", "redis://localhost:6379/1"),
        default_timezone=_env("DEFAULT_TIMEZONE", "America/New_York"),
    )
