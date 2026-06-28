"""CLI entrypoint.

Usage:
    python -m app.main sync            # one sync cycle (used by GitHub Actions)
    python -m app.main report          # generate + email the weekly report
    python -m app.main scheduler       # run the blocking APScheduler loop
    python -m app.main init-db         # create database tables
    python -m app.main serve           # run the FastAPI app via uvicorn
"""
from __future__ import annotations

import argparse
import sys

from app.database.session import init_db
from app.utils.logging_config import get_logger

logger = get_logger(__name__)


def cmd_sync() -> int:
    from app.services.sync_service import SyncService

    init_db()
    summary = SyncService().sync_tenders()
    print(summary.as_dict())
    return 0


def cmd_report() -> int:
    from app.reports.weekly_report import WeeklyReportGenerator

    init_db()
    result = WeeklyReportGenerator().generate_and_send()
    print({"xlsx": str(result["xlsx"]), "csv": str(result["csv"])})
    return 0


def cmd_scheduler() -> int:
    from app.schedulers.scheduler import start

    start()
    return 0


def cmd_init_db() -> int:
    init_db()
    print("Database initialised")
    return 0


def cmd_serve() -> int:
    import uvicorn

    uvicorn.run("app.api.app:app", host="0.0.0.0", port=8000, reload=False)
    return 0


COMMANDS = {
    "sync": cmd_sync,
    "report": cmd_report,
    "scheduler": cmd_scheduler,
    "init-db": cmd_init_db,
    "serve": cmd_serve,
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="GeM HVAC Tender Monitor")
    parser.add_argument("command", choices=sorted(COMMANDS), help="Action to run")
    args = parser.parse_args(argv)
    return COMMANDS[args.command]()


if __name__ == "__main__":
    sys.exit(main())
