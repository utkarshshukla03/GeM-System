"""Orchestrates the collect -> filter -> classify -> persist -> detect ->
notify pipeline. This is the home of ``sync_tenders()``.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional

from app.collectors.base import RawTender, TenderCollector
from app.collectors.factory import get_collector
from app.filters.ai_classifier import AIClassifier
from app.filters.tender_filter import TenderFilter
from app.models.tender import (
    ChangeType,
    NotificationType,
    Tender,
    TenderChange,
    TenderStatus,
)
from app.repositories.tender_repository import TenderRepository
from app.services.change_detector import ChangeDetector, DetectedChange
from app.config.settings import get_settings, get_yaml_config
from app.database.session import session_scope
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

# Maps a change type to the notification it triggers.
_CHANGE_NOTIFICATION = {
    ChangeType.CORRIGENDUM: NotificationType.CORRIGENDUM,
    ChangeType.DEADLINE_EXTENSION: NotificationType.DEADLINE_EXTENSION,
    ChangeType.VALUE_CHANGE: NotificationType.VALUE_CHANGE,
}
_UPDATE_CHANGE_TYPES = {ChangeType.TITLE, ChangeType.DESCRIPTION, ChangeType.CATEGORY}


@dataclass
class SyncSummary:
    collected: int = 0
    matched: int = 0
    created: int = 0
    updated: int = 0
    skipped_low_score: int = 0
    skipped_low_value: int = 0
    notifications_sent: int = 0
    errors: List[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "collected": self.collected,
            "matched": self.matched,
            "created": self.created,
            "updated": self.updated,
            "skipped_low_score": self.skipped_low_score,
            "skipped_low_value": self.skipped_low_value,
            "notifications_sent": self.notifications_sent,
            "errors": self.errors,
        }


class SyncService:
    def __init__(
        self,
        collector: Optional[TenderCollector] = None,
        tender_filter: Optional[TenderFilter] = None,
        classifier: Optional[AIClassifier] = None,
        notifier=None,
    ) -> None:
        settings = get_settings()
        self.collector = collector or get_collector()
        self.filter = tender_filter or TenderFilter(min_score=settings.min_match_score)
        self.classifier = classifier or AIClassifier()
        self.change_detector = ChangeDetector()
        self.min_value = float(
            get_yaml_config().get("filters", {}).get(
                "min_tender_value", settings.min_tender_value
            )
        )
        # Lazy import to avoid a hard dependency when notifications are unused.
        if notifier is None:
            from app.notifications.email_notifier import EmailNotifier

            notifier = EmailNotifier()
        self.notifier = notifier

    def sync_tenders(self) -> SyncSummary:
        """Run one full synchronization cycle."""
        summary = SyncSummary()
        raw_tenders = self.collector.collect_new_tenders()
        summary.collected = len(raw_tenders)
        logger.info("Collected %d candidate tenders", summary.collected)

        with session_scope() as session:
            repo = TenderRepository(session)
            for raw in raw_tenders:
                try:
                    self._process_one(repo, raw, summary)
                except Exception as exc:  # isolate per-tender failures
                    logger.exception("Failed to process %s", raw.gem_tender_id)
                    summary.errors.append(f"{raw.gem_tender_id}: {exc}")

        logger.info("Sync complete: %s", summary.as_dict())
        return summary

    # --- per-tender handling --------------------------------------------
    def _process_one(self, repo: TenderRepository, raw: RawTender, summary: SyncSummary) -> None:
        match = self.filter.evaluate(raw.title or "", raw.description or "", raw.category or "")
        classification = self.classifier.classify(
            raw.title or "", raw.description or "", raw.category or ""
        )

        relevant = match.is_hvac or classification.is_hvac
        if not relevant:
            summary.skipped_low_score += 1
            return
        summary.matched += 1

        # Value gate.
        if (
            self.min_value
            and raw.estimated_value is not None
            and raw.estimated_value < self.min_value
        ):
            summary.skipped_low_value += 1
            return

        existing = repo.get_by_gem_id(raw.gem_tender_id)
        if existing is None:
            self._create(repo, raw, match, classification, summary)
        else:
            self._update(repo, existing, raw, match, classification, summary)

    def _create(self, repo, raw, match, classification, summary) -> None:
        tender = Tender(
            gem_tender_id=raw.gem_tender_id,
            title=raw.title,
            department=raw.department,
            category=raw.category,
            description=raw.description,
            estimated_value=raw.estimated_value,
            publication_date=raw.publication_date,
            closing_date=raw.closing_date,
            location=raw.location,
            url=raw.url,
            status=TenderStatus.NEW,
            match_score=match.score,
            matched_keywords=", ".join(match.matched_keywords),
            classification=match.classification or classification.category,
        )
        repo.add(tender)
        summary.created += 1
        logger.info("New tender %s (score=%.2f)", tender.gem_tender_id, match.score)

        if not repo.notification_exists(tender.id, NotificationType.NEW_TENDER):
            if self.notifier.send_new_tender(tender):
                repo.record_notification(tender.id, NotificationType.NEW_TENDER)
                summary.notifications_sent += 1

    def _update(self, repo, existing, raw, match, classification, summary) -> None:
        changes = self.change_detector.detect(existing, raw)
        if not changes:
            return

        # Apply the new values and persist a change-history row each.
        for change in changes:
            existing.changes.append(
                TenderChange(
                    change_type=change.change_type,
                    old_value=str(change.old_value) if change.old_value is not None else None,
                    new_value=str(change.new_value) if change.new_value is not None else None,
                )
            )

        existing.title = raw.title or existing.title
        existing.description = raw.description or existing.description
        existing.category = raw.category or existing.category
        if raw.estimated_value is not None:
            existing.estimated_value = raw.estimated_value
        if raw.closing_date is not None:
            existing.closing_date = raw.closing_date
        existing.status = TenderStatus.UPDATED
        existing.match_score = match.score
        existing.matched_keywords = ", ".join(match.matched_keywords)
        repo.session.flush()
        summary.updated += 1
        logger.info("Updated tender %s with %d change(s)", existing.gem_tender_id, len(changes))

        summary.notifications_sent += self._notify_changes(repo, existing, changes)

    def _notify_changes(self, repo, tender: Tender, changes: List[DetectedChange]) -> int:
        sent = 0
        update_bundle: List[DetectedChange] = []

        for change in changes:
            if change.change_type in _UPDATE_CHANGE_TYPES:
                update_bundle.append(change)
                continue
            notif_type = _CHANGE_NOTIFICATION[change.change_type]
            dedupe_key = (change.new_value or "")[:120]
            if repo.notification_exists(tender.id, notif_type, dedupe_key):
                continue
            ok = self._dispatch_single(tender, change)
            if ok:
                repo.record_notification(tender.id, notif_type, dedupe_key)
                sent += 1

        if update_bundle:
            dedupe_key = ",".join(c.change_type.value for c in update_bundle)
            if not repo.notification_exists(tender.id, NotificationType.UPDATE, dedupe_key):
                if self.notifier.send_update(tender, update_bundle):
                    repo.record_notification(tender.id, NotificationType.UPDATE, dedupe_key)
                    sent += 1
        return sent

    def _dispatch_single(self, tender: Tender, change: DetectedChange) -> bool:
        if change.change_type == ChangeType.CORRIGENDUM:
            return self.notifier.send_corrigendum(tender, change)
        if change.change_type == ChangeType.DEADLINE_EXTENSION:
            return self.notifier.send_deadline_extension(tender, change)
        if change.change_type == ChangeType.VALUE_CHANGE:
            return self.notifier.send_value_change(tender, change)
        return False
