"""Plain-text + HTML email body builders for each notification type."""
from __future__ import annotations

import datetime as dt
from typing import List

from app.models.tender import Tender
from app.services.change_detector import DetectedChange


def _fmt_value(v) -> str:
    return f"₹{v:,.0f}" if v is not None else "N/A"


def _fmt_date(d) -> str:
    if isinstance(d, dt.datetime):
        return d.strftime("%d-%b-%Y")
    return str(d) if d else "N/A"


def _tender_fields(tender: Tender) -> List[tuple]:
    return [
        ("Title", tender.title),
        ("Department", tender.department or "N/A"),
        ("Tender Value", _fmt_value(tender.estimated_value)),
        ("Location", tender.location or "N/A"),
        ("Closing Date", _fmt_date(tender.closing_date)),
        ("Category", tender.classification or tender.category or "N/A"),
        ("Match Score", f"{tender.match_score:.2f}"),
        ("Matching Keywords", tender.matched_keywords or "N/A"),
        ("Tender Link", tender.url or "N/A"),
    ]


def _html_table(rows: List[tuple]) -> str:
    body = "".join(
        f"<tr><td style='padding:4px 12px;font-weight:bold;"
        f"vertical-align:top'>{k}</td><td style='padding:4px 12px'>{v}</td></tr>"
        for k, v in rows
    )
    return f"<table style='border-collapse:collapse;font-family:Arial,sans-serif'>{body}</table>"


def _text_table(rows: List[tuple]) -> str:
    return "\n".join(f"{k}: {v}" for k, v in rows)


def new_tender_email(tender: Tender) -> "tuple[str, str, str]":
    subject = "🚨 New HVAC Tender Found"
    rows = _tender_fields(tender)
    text = f"A new HVAC/refrigeration tender was found.\n\n{_text_table(rows)}"
    html = f"<h2>🚨 New HVAC Tender Found</h2>{_html_table(rows)}"
    return subject, text, html


def update_email(tender: Tender, changes: List[DetectedChange]) -> "tuple[str, str, str]":
    subject = "📢 HVAC Tender Updated"
    change_rows = [
        (c.change_type.value.replace("_", " ").title(), f"{c.old_value} → {c.new_value}")
        for c in changes
    ]
    rows = [("Title", tender.title), ("Tender Link", tender.url or "N/A")] + change_rows
    text = (
        "An HVAC tender you are tracking was updated.\n\n"
        + _text_table(rows)
        + "\n\nWhat changed:\n"
        + "\n".join(f"- {k}: {v}" for k, v in change_rows)
    )
    html = (
        f"<h2>📢 HVAC Tender Updated</h2>{_html_table(rows)}"
        f"<h3>What changed</h3>{_html_table(change_rows)}"
    )
    return subject, text, html


def corrigendum_email(tender: Tender, change: DetectedChange) -> "tuple[str, str, str]":
    subject = "📄 HVAC Tender Corrigendum"
    rows = [
        ("Title", tender.title),
        ("Department", tender.department or "N/A"),
        ("Detail", change.new_value or "Corrigendum issued"),
        ("Tender Link", tender.url or "N/A"),
    ]
    text = f"A corrigendum was issued for an HVAC tender.\n\n{_text_table(rows)}"
    html = f"<h2>📄 HVAC Tender Corrigendum</h2>{_html_table(rows)}"
    return subject, text, html


def deadline_extension_email(tender: Tender, change: DetectedChange) -> "tuple[str, str, str]":
    subject = "⏳ HVAC Tender Deadline Extended"
    rows = [
        ("Title", tender.title),
        ("Old Closing Date", change.old_value or "N/A"),
        ("New Closing Date", change.new_value or "N/A"),
        ("Tender Link", tender.url or "N/A"),
    ]
    text = f"The closing date of an HVAC tender changed.\n\n{_text_table(rows)}"
    html = f"<h2>⏳ HVAC Tender Deadline Extended</h2>{_html_table(rows)}"
    return subject, text, html


def value_change_email(tender: Tender, change: DetectedChange) -> "tuple[str, str, str]":
    subject = "💰 HVAC Tender Value Changed"
    rows = [
        ("Title", tender.title),
        ("Old Value", change.old_value or "N/A"),
        ("New Value", change.new_value or "N/A"),
        ("Tender Link", tender.url or "N/A"),
    ]
    text = f"The estimated value of an HVAC tender changed.\n\n{_text_table(rows)}"
    html = f"<h2>💰 HVAC Tender Value Changed</h2>{_html_table(rows)}"
    return subject, text, html
