"""Tests for change detection."""
from __future__ import annotations

import datetime as dt

from app.collectors.base import RawTender
from app.models.tender import ChangeType, Tender
from app.services.change_detector import ChangeDetector


def _tender(**kw) -> Tender:
    base = dict(
        gem_tender_id="X1",
        title="AC tender",
        description="desc",
        category="HVAC",
        estimated_value=100000.0,
        closing_date=dt.datetime(2026, 7, 15),
    )
    base.update(kw)
    return Tender(**base)


def test_no_changes():
    existing = _tender()
    incoming = RawTender(
        gem_tender_id="X1", title="AC tender", description="desc",
        category="HVAC", estimated_value=100000.0,
        closing_date=dt.datetime(2026, 7, 15),
    )
    assert ChangeDetector().detect(existing, incoming) == []


def test_detects_value_and_deadline_change():
    existing = _tender()
    incoming = RawTender(
        gem_tender_id="X1", title="AC tender", description="desc",
        category="HVAC", estimated_value=400000.0,
        closing_date=dt.datetime(2026, 7, 25),
    )
    changes = ChangeDetector().detect(existing, incoming)
    types = {c.change_type for c in changes}
    assert ChangeType.VALUE_CHANGE in types
    assert ChangeType.DEADLINE_EXTENSION in types


def test_detects_corrigendum_flag():
    existing = _tender()
    incoming = RawTender(
        gem_tender_id="X1", title="AC tender", description="desc",
        category="HVAC", estimated_value=100000.0,
        closing_date=dt.datetime(2026, 7, 15), is_corrigendum=True,
    )
    changes = ChangeDetector().detect(existing, incoming)
    assert any(c.change_type == ChangeType.CORRIGENDUM for c in changes)


def test_detects_title_change():
    existing = _tender()
    incoming = RawTender(
        gem_tender_id="X1", title="Updated AC tender", description="desc",
        category="HVAC", estimated_value=100000.0,
        closing_date=dt.datetime(2026, 7, 15),
    )
    changes = ChangeDetector().detect(existing, incoming)
    assert any(c.change_type == ChangeType.TITLE for c in changes)
