"""Tests for the weekly report generator and the email notifier dry-run."""
from __future__ import annotations

from pathlib import Path

from app.collectors.sample_collector import SampleCollector
from app.notifications.email_notifier import EmailNotifier
from app.reports.weekly_report import WeeklyReportGenerator
from app.services.sync_service import SyncService


def test_weekly_report_generates_files(tmp_path, recording_notifier):
    SyncService(collector=SampleCollector(), notifier=recording_notifier).sync_tenders()

    gen = WeeklyReportGenerator(output_dir=str(tmp_path / "reports"))
    result = gen.generate()

    assert Path(result["xlsx"]).exists()
    assert Path(result["csv"]).exists()
    metrics = {r["Metric"]: r["Value"] for r in result["summary"]}
    assert metrics["New tenders"] == 4


def test_report_generate_and_send_uses_notifier(tmp_path, recording_notifier):
    SyncService(collector=SampleCollector(), notifier=recording_notifier).sync_tenders()
    gen = WeeklyReportGenerator(output_dir=str(tmp_path / "reports"))
    gen.generate_and_send(notifier=recording_notifier)
    assert any(c[0] == "report" for c in recording_notifier.calls)


def test_email_notifier_dry_run_returns_true():
    # EMAIL_ENABLED=false in test env -> dry-run path returns True.
    notifier = EmailNotifier()
    from app.models.tender import Tender

    tender = Tender(gem_tender_id="Z1", title="Chiller AMC", match_score=0.9)
    assert notifier.send_new_tender(tender) is True
