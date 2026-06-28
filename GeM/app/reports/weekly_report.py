"""Weekly report generator — produces an Excel workbook + CSV summary and
emails them to the configured recipient.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import List, Optional

import pandas as pd

from app.config.settings import get_settings, get_yaml_config
from app.database.session import session_scope
from app.models.tender import ChangeType, NotificationType, Tender
from app.repositories.tender_repository import TenderRepository
from app.utils.logging_config import get_logger

logger = get_logger(__name__)


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _tender_rows(tenders: List[Tender]) -> List[dict]:
    return [
        {
            "GeM ID": t.gem_tender_id,
            "Title": t.title,
            "Department": t.department,
            "Category": t.classification or t.category,
            "Estimated Value": t.estimated_value,
            "Location": t.location,
            "Publication Date": t.publication_date,
            "Closing Date": t.closing_date,
            "Match Score": t.match_score,
            "URL": t.url,
        }
        for t in tenders
    ]


class WeeklyReportGenerator:
    def __init__(self, output_dir: Optional[str] = None) -> None:
        cfg = get_yaml_config().get("report", {})
        self.output_dir = Path(output_dir or cfg.get("output_dir", "./reports_output"))
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, since: Optional[dt.datetime] = None) -> "dict[str, Path]":
        since = since or (_utcnow() - dt.timedelta(days=7))
        upcoming_horizon = _utcnow() + dt.timedelta(days=14)

        with session_scope() as session:
            repo = TenderRepository(session)
            new_tenders = repo.created_since(since)
            updated_tenders = repo.updated_since(since)
            corrigenda = repo.changes_since(since, ChangeType.CORRIGENDUM)
            extensions = repo.changes_since(since, ChangeType.DEADLINE_EXTENSION)
            top_depts = repo.top_departments(limit=10)
            upcoming = repo.upcoming_closing(upcoming_horizon)

            new_rows = _tender_rows(new_tenders)
            updated_rows = _tender_rows(updated_tenders)
            corrigenda_rows = [
                {"Change Detected At": c.detected_at, "Tender ID": c.tender_id, "Detail": c.new_value}
                for c in corrigenda
            ]
            extension_rows = [
                {
                    "Detected At": c.detected_at,
                    "Tender ID": c.tender_id,
                    "Old": c.old_value,
                    "New": c.new_value,
                }
                for c in extensions
            ]
            dept_rows = [{"Department": d[0], "Tender Count": d[1]} for d in top_depts]
            upcoming_rows = _tender_rows(upcoming)

            values = [t.estimated_value for t in new_tenders if t.estimated_value]
            summary_rows = [
                {"Metric": "New tenders", "Value": len(new_tenders)},
                {"Metric": "Updated tenders", "Value": len(updated_tenders)},
                {"Metric": "Corrigenda", "Value": len(corrigenda)},
                {"Metric": "Deadline extensions", "Value": len(extensions)},
                {"Metric": "Total estimated value (new)", "Value": sum(values)},
                {
                    "Metric": "Average estimated value (new)",
                    "Value": round(sum(values) / len(values), 2) if values else 0,
                },
            ]

        stamp = since.strftime("%Y%m%d")
        xlsx_path = self.output_dir / f"weekly_report_{stamp}.xlsx"
        csv_path = self.output_dir / f"weekly_report_{stamp}.csv"

        sheets = {
            "Summary": pd.DataFrame(summary_rows),
            "New Tenders": pd.DataFrame(new_rows),
            "Updated Tenders": pd.DataFrame(updated_rows),
            "Corrigenda": pd.DataFrame(corrigenda_rows),
            "Deadline Extensions": pd.DataFrame(extension_rows),
            "Top Departments": pd.DataFrame(dept_rows),
            "Upcoming Closing": pd.DataFrame(upcoming_rows),
        }

        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            for name, df in sheets.items():
                (df if not df.empty else pd.DataFrame({"info": ["No data"]})).to_excel(
                    writer, sheet_name=name[:31], index=False
                )

        # CSV holds the most actionable sheet: new tenders.
        new_df = pd.DataFrame(new_rows)
        (new_df if not new_df.empty else pd.DataFrame({"info": ["No new tenders"]})).to_csv(
            csv_path, index=False
        )

        logger.info("Weekly report written: %s / %s", xlsx_path, csv_path)
        return {"xlsx": xlsx_path, "csv": csv_path, "summary": summary_rows}

    def generate_and_send(self, notifier=None, since: Optional[dt.datetime] = None) -> "dict[str, Path]":
        result = self.generate(since=since)
        if notifier is None:
            from app.notifications.email_notifier import EmailNotifier

            notifier = EmailNotifier()

        summary = result["summary"]
        text_lines = [f"{r['Metric']}: {r['Value']}" for r in summary]
        text = "Weekly GeM HVAC Tender Report\n\n" + "\n".join(text_lines)
        html = (
            "<h2>📊 Weekly GeM HVAC Tender Report</h2><ul>"
            + "".join(f"<li><b>{r['Metric']}</b>: {r['Value']}</li>" for r in summary)
            + "</ul>"
        )
        notifier.send_report(
            subject="📊 Weekly HVAC Tender Report",
            text=text,
            html=html,
            attachments=[str(result["xlsx"]), str(result["csv"])],
        )

        # Record that the weekly report went out (tender_id is NULL).
        with session_scope() as session:
            TenderRepository(session).record_notification(
                None, NotificationType.WEEKLY_REPORT
            )
        return result
