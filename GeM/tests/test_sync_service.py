"""End-to-end tests for the sync pipeline using the sample collector."""
from __future__ import annotations

import datetime as dt

from app.collectors.base import RawTender
from app.collectors.sample_collector import SampleCollector
from app.database.session import session_scope
from app.repositories.tender_repository import TenderRepository
from app.services.sync_service import SyncService


def test_sync_creates_hvac_tenders_and_notifies(recording_notifier):
    service = SyncService(notifier=recording_notifier)
    summary = service.sync_tenders()

    # 4 of 5 sample tenders are HVAC-related; the stationery one is excluded.
    assert summary.matched == 4
    assert summary.created == 4
    assert summary.skipped_low_score == 1
    # One "new tender" notification per created tender.
    new_notifs = [c for c in recording_notifier.calls if c[0] == "new"]
    assert len(new_notifs) == 4


def test_sync_is_idempotent(recording_notifier):
    service = SyncService(notifier=recording_notifier)
    service.sync_tenders()
    recording_notifier.calls.clear()
    summary2 = service.sync_tenders()

    # Second run creates nothing and sends no new notifications.
    assert summary2.created == 0
    assert summary2.notifications_sent == 0
    assert recording_notifier.calls == []


def test_sync_detects_update_and_notifies(recording_notifier):
    initial = [
        RawTender(
            gem_tender_id="T1",
            title="Supply of Split AC",
            category="HVAC",
            estimated_value=500000,
            closing_date=dt.datetime(2026, 7, 15),
        )
    ]
    service = SyncService(
        collector=SampleCollector(initial), notifier=recording_notifier
    )
    service.sync_tenders()
    recording_notifier.calls.clear()

    # Same tender, later deadline and higher value.
    updated = [
        RawTender(
            gem_tender_id="T1",
            title="Supply of Split AC",
            category="HVAC",
            estimated_value=800000,
            closing_date=dt.datetime(2026, 7, 25),
        )
    ]
    service.collector = SampleCollector(updated)
    summary = service.sync_tenders()

    assert summary.updated == 1
    kinds = {c[0] for c in recording_notifier.calls}
    assert "deadline" in kinds
    assert "value" in kinds

    with session_scope() as session:
        tender = TenderRepository(session).get_by_gem_id("T1")
        assert tender.estimated_value == 800000
        assert len(tender.changes) >= 2


def test_value_gate_skips_cheap_tenders(recording_notifier):
    cheap = [
        RawTender(
            gem_tender_id="C1",
            title="Tiny AC repair",
            category="HVAC",
            description="split ac servicing",
            estimated_value=5000,  # below min_tender_value (100000)
        )
    ]
    service = SyncService(
        collector=SampleCollector(cheap), notifier=recording_notifier
    )
    summary = service.sync_tenders()
    assert summary.created == 0
    assert summary.skipped_low_value == 1
