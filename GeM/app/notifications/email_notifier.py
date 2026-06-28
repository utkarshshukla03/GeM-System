"""Gmail-SMTP email notifier.

When ``EMAIL_ENABLED`` is false (or SMTP credentials are missing), emails are
logged instead of sent — so the pipeline is fully exercisable in CI/dev without
real credentials. All methods return ``True`` on success so the caller can
record the notification only when delivery (or the dry-run log) succeeded.
"""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage
from typing import List, Optional, Sequence

from app.config.settings import get_settings, get_yaml_config
from app.models.tender import Tender
from app.notifications import templates
from app.services.change_detector import DetectedChange
from app.utils.logging_config import get_logger

logger = get_logger(__name__)


class EmailNotifier:
    def __init__(self, recipient: Optional[str] = None) -> None:
        self.settings = get_settings()
        yaml_email = get_yaml_config().get("notifications", {}).get("email", {})
        self.recipient = (
            recipient or yaml_email.get("recipient") or self.settings.notification_email
        )
        self._toggles = yaml_email

    # --- typed senders ---------------------------------------------------
    def send_new_tender(self, tender: Tender) -> bool:
        if not self._enabled("on_new_tender"):
            return False
        return self._send(*templates.new_tender_email(tender))

    def send_update(self, tender: Tender, changes: List[DetectedChange]) -> bool:
        if not self._enabled("on_update"):
            return False
        return self._send(*templates.update_email(tender, changes))

    def send_corrigendum(self, tender: Tender, change: DetectedChange) -> bool:
        if not self._enabled("on_corrigendum"):
            return False
        return self._send(*templates.corrigendum_email(tender, change))

    def send_deadline_extension(self, tender: Tender, change: DetectedChange) -> bool:
        if not self._enabled("on_deadline_extension"):
            return False
        return self._send(*templates.deadline_extension_email(tender, change))

    def send_value_change(self, tender: Tender, change: DetectedChange) -> bool:
        if not self._enabled("on_value_change"):
            return False
        return self._send(*templates.value_change_email(tender, change))

    def send_report(
        self, subject: str, text: str, html: str, attachments: Sequence[str] = ()
    ) -> bool:
        return self._send(subject, text, html, attachments=attachments)

    # --- transport -------------------------------------------------------
    def _enabled(self, toggle: str) -> bool:
        return bool(self._toggles.get(toggle, True))

    def _send(
        self, subject: str, text: str, html: str, attachments: Sequence[str] = ()
    ) -> bool:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.settings.smtp_username or "gem-hvac-monitor@localhost"
        msg["To"] = self.recipient
        msg.set_content(text)
        msg.add_alternative(html, subtype="html")

        for path in attachments:
            try:
                with open(path, "rb") as fh:
                    data = fh.read()
                filename = path.split("/")[-1]
                msg.add_attachment(
                    data,
                    maintype="application",
                    subtype="octet-stream",
                    filename=filename,
                )
            except OSError as exc:
                logger.warning("Could not attach %s: %s", path, exc)

        if not self.settings.email_enabled or not self.settings.smtp_password:
            logger.info(
                "[DRY-RUN email] to=%s subject=%r (EMAIL_ENABLED=%s, credentials present=%s)",
                self.recipient,
                subject,
                self.settings.email_enabled,
                bool(self.settings.smtp_password),
            )
            return True

        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(
                self.settings.smtp_host, self.settings.smtp_port, timeout=30
            ) as server:
                server.starttls(context=context)
                server.login(self.settings.smtp_username, self.settings.smtp_password)
                server.send_message(msg)
            logger.info("Sent %r to %s", subject, self.recipient)
            return True
        except Exception as exc:  # delivery failures must not crash the sync
            logger.error("Email send failed (%r): %s", subject, exc)
            return False
