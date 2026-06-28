"""Application settings.

Secrets and environment-specific values come from environment variables (or a
local ``.env`` file). Business/domain configuration comes from ``config.yaml``
(loaded lazily via :func:`get_yaml_config`). The two are intentionally kept
separate so secrets never end up in version-controlled YAML.
"""
from __future__ import annotations

import functools
from pathlib import Path
from typing import Any, Dict

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven settings (secrets + infrastructure)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Database ---
    database_url: str = Field(default="sqlite:///./data/gem.db")

    # --- Email ---
    smtp_host: str = Field(default="smtp.gmail.com")
    smtp_port: int = Field(default=587)
    smtp_username: str = Field(default="")
    smtp_password: str = Field(default="")
    notification_email: str = Field(default="shuklamanoj7425@gmail.com")
    email_enabled: bool = Field(default=True)

    # --- Collector ---
    collector_source: str = Field(default="sample")  # "sample" | "gem"
    gem_base_url: str = Field(default="https://bidplus.gem.gov.in")
    collector_timeout: int = Field(default=30)
    collector_max_retries: int = Field(default=3)
    collector_rate_limit_seconds: float = Field(default=2.0)

    # --- Filtering ---
    min_match_score: float = Field(default=0.35)
    min_tender_value: float = Field(default=100000)

    # --- App ---
    log_level: str = Field(default="INFO")
    debug: bool = Field(default=False)
    config_path: str = Field(default="./config.yaml")


@functools.lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()


@functools.lru_cache
def get_yaml_config() -> Dict[str, Any]:
    """Load and cache ``config.yaml``. Returns ``{}`` if the file is absent."""
    path = Path(get_settings().config_path)
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}
