"""Structured, rotating logging configuration.

Sensitive values (passwords, app passwords) are masked before they reach any
handler via :class:`SensitiveFilter`.
"""
from __future__ import annotations

import logging
import logging.handlers
import re
from pathlib import Path
from typing import Iterable

from app.config.settings import get_settings

_CONFIGURED = False

# Patterns that should never appear in logs in cleartext.
_SENSITIVE_PATTERNS = [
    re.compile(r"(password['\"]?\s*[:=]\s*)(\S+)", re.IGNORECASE),
    re.compile(r"(app_?password['\"]?\s*[:=]\s*)(\S+)", re.IGNORECASE),
    re.compile(r"(smtp_password['\"]?\s*[:=]\s*)(\S+)", re.IGNORECASE),
]


class SensitiveFilter(logging.Filter):
    """Redact secret-looking substrings from log records."""

    def __init__(self, extra_secrets: Iterable[str] = ()) -> None:
        super().__init__()
        self._extra = [s for s in extra_secrets if s]

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in _SENSITIVE_PATTERNS:
            message = pattern.sub(r"\1***", message)
        for secret in self._extra:
            message = message.replace(secret, "***")
        record.msg = message
        record.args = ()
        return True


def setup_logging() -> None:
    """Configure root logging once (idempotent)."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    settings = get_settings()
    level = logging.DEBUG if settings.debug else getattr(
        logging, settings.log_level.upper(), logging.INFO
    )

    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    sensitive = SensitiveFilter(extra_secrets=[settings.smtp_password])

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    console.addFilter(sensitive)

    file_handler = logging.handlers.RotatingFileHandler(
        log_dir / "app.log", maxBytes=5_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    file_handler.addFilter(sensitive)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(file_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger."""
    setup_logging()
    return logging.getLogger(name)
