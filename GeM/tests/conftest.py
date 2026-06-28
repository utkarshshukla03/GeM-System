"""Shared pytest fixtures.

A fresh in-memory-ish SQLite DB (temp file) is bound for each test, the config
caches are cleared, and email sending is disabled so nothing leaves the box.
"""
from __future__ import annotations

import os

import pytest

# Configure environment BEFORE importing app settings.
os.environ.setdefault("EMAIL_ENABLED", "false")
os.environ.setdefault("SMTP_PASSWORD", "")
os.environ.setdefault("COLLECTOR_SOURCE", "sample")


@pytest.fixture(autouse=True)
def _temp_db(tmp_path, monkeypatch):
    from app.config import settings as settings_mod
    from app.database import session as session_mod

    db_file = tmp_path / "test.db"
    db_url = f"sqlite:///{db_file}"

    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("EMAIL_ENABLED", "false")
    # Bust the settings/yaml caches so the new env is picked up.
    settings_mod.get_settings.cache_clear()
    settings_mod.get_yaml_config.cache_clear()

    session_mod.reset_engine_for_tests(db_url)
    session_mod.init_db()
    yield
    settings_mod.get_settings.cache_clear()
    settings_mod.get_yaml_config.cache_clear()


@pytest.fixture
def recording_notifier():
    """A notifier that records calls instead of sending email."""

    class RecordingNotifier:
        def __init__(self):
            self.calls = []

        def _record(self, kind):
            self.calls.append(kind)
            return True

        def send_new_tender(self, tender):
            return self._record(("new", tender.gem_tender_id))

        def send_update(self, tender, changes):
            return self._record(("update", tender.gem_tender_id, len(changes)))

        def send_corrigendum(self, tender, change):
            return self._record(("corrigendum", tender.gem_tender_id))

        def send_deadline_extension(self, tender, change):
            return self._record(("deadline", tender.gem_tender_id))

        def send_value_change(self, tender, change):
            return self._record(("value", tender.gem_tender_id))

        def send_report(self, subject, text, html, attachments=()):
            return self._record(("report", subject))

    return RecordingNotifier()
