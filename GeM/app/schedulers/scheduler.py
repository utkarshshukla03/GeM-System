"""APScheduler wiring for the two recurring jobs.

  * sync_tenders        — every N minutes (default 30)
  * weekly report       — every Monday at 08:00

These same callables are also invoked directly by the GitHub Actions workflows
(see :mod:`app.main`), so scheduling and one-shot CI runs share one code path.
"""
from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config.settings import get_yaml_config
from app.reports.weekly_report import WeeklyReportGenerator
from app.services.sync_service import SyncService
from app.utils.logging_config import get_logger

logger = get_logger(__name__)


def run_sync() -> None:
    logger.info("Scheduled sync starting")
    SyncService().sync_tenders()


def run_weekly_report() -> None:
    logger.info("Scheduled weekly report starting")
    WeeklyReportGenerator().generate_and_send()


def build_scheduler() -> BlockingScheduler:
    cfg = get_yaml_config()
    sync_minutes = int(cfg.get("scheduler", {}).get("sync_interval_minutes", 30))
    report_cfg = cfg.get("report", {})
    weekday = int(report_cfg.get("weekday", 0))
    hour = int(report_cfg.get("hour", 8))

    scheduler = BlockingScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(
        run_sync,
        IntervalTrigger(minutes=sync_minutes),
        id="sync_tenders",
        name="Tender sync",
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        run_weekly_report,
        CronTrigger(day_of_week=weekday, hour=hour, minute=0),
        id="weekly_report",
        name="Weekly report",
        max_instances=1,
        coalesce=True,
    )
    logger.info(
        "Scheduler configured: sync every %d min, report on weekday %d at %02d:00",
        sync_minutes,
        weekday,
        hour,
    )
    return scheduler


def start() -> None:
    from app.database.session import init_db

    init_db()
    scheduler = build_scheduler()
    logger.info("Starting blocking scheduler (Ctrl+C to stop)")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")


if __name__ == "__main__":
    start()
