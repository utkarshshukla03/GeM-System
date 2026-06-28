"""Tests for the CLI entrypoint and scheduler wiring."""
from __future__ import annotations

from app.main import main
from app.schedulers.scheduler import build_scheduler


def test_main_init_db(capsys):
    assert main(["init-db"]) == 0
    assert "initialised" in capsys.readouterr().out.lower()


def test_main_sync_runs_with_sample(capsys):
    # COLLECTOR_SOURCE=sample + EMAIL_ENABLED=false in test env -> dry-run.
    assert main(["sync"]) == 0
    out = capsys.readouterr().out
    assert "created" in out


def test_main_report_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["report"]) == 0


def test_build_scheduler_has_two_jobs():
    scheduler = build_scheduler()
    job_ids = {j.id for j in scheduler.get_jobs()}
    assert job_ids == {"sync_tenders", "weekly_report"}
