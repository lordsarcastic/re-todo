from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    django_secret_key: str = Field("insecure-dev-key", alias="DJANGO_SECRET_KEY")
    django_debug: bool = Field(True, alias="DJANGO_DEBUG")
    django_allowed_hosts_raw: str = Field("*", alias="DJANGO_ALLOWED_HOSTS")
    database_url: str = Field(
        default="postgres://retodo:retodo@db:5432/retodo",
        alias="DATABASE_URL",
    )
    readd_grace_seconds: int = Field(0, alias="READD_GRACE_SECONDS")
    reminder_lookback_hours: int = Field(3, alias="REMINDER_LOOKBACK_HOURS")
    reminder_email_from: str = Field("no-reply@retodo.local", alias="REMINDER_EMAIL_FROM")
    redis_url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")
    app_version: str = Field("dev", alias="APP_VERSION")
    app_commit: str = Field("unknown", alias="APP_COMMIT")

    @staticmethod
    def _parse_hosts(value: Any) -> list[str]:
        if value is None or value == "":
            return ["*"]
        if isinstance(value, list):
            hosts = [str(host).strip() for host in value if str(host).strip()]
            return hosts or ["*"]
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, list):
                        hosts = [str(host).strip() for host in parsed if str(host).strip()]
                        if hosts:
                            return hosts
                except ValueError:
                    pass
            hosts = [host.strip() for host in stripped.split(",") if host.strip()]
            return hosts or ["*"]
        return ["*"]

    @property
    def django_allowed_hosts(self) -> list[str]:
        return self._parse_hosts(self.django_allowed_hosts_raw)


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()
