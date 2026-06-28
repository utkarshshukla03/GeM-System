"""Tests for collectors (parsing/helpers) and the collector factory.

The live GeM collector is tested at the parse/helper level with no network."""
from __future__ import annotations

import datetime as dt

import pytest

from app.collectors.factory import get_collector
from app.collectors.gem_collector import GeMCollector, _parse_date, _to_float
from app.collectors.sample_collector import SampleCollector


def test_factory_returns_sample_by_default():
    assert isinstance(get_collector(), SampleCollector)


def test_factory_returns_gem_when_configured(monkeypatch):
    from app.config import settings as settings_mod

    monkeypatch.setenv("COLLECTOR_SOURCE", "gem")
    settings_mod.get_settings.cache_clear()
    try:
        assert isinstance(get_collector(), GeMCollector)
    finally:
        monkeypatch.setenv("COLLECTOR_SOURCE", "sample")
        settings_mod.get_settings.cache_clear()


def test_sample_collector_details_lookup():
    c = SampleCollector()
    tenders = c.collect_new_tenders()
    first = tenders[0]
    assert c.collect_tender_details(first.gem_tender_id) is first
    assert c.collect_tender_details("does-not-exist") is None


def test_to_float_variants():
    assert _to_float("12,50,000") == 1250000.0
    assert _to_float("₹ 500000 ") == 500000.0
    assert _to_float(None) is None
    assert _to_float("not-a-number") is None


def test_parse_date_variants():
    assert _parse_date("2026-07-15") == dt.datetime(2026, 7, 15)
    assert _parse_date("15-07-2026") == dt.datetime(2026, 7, 15)
    assert _parse_date(None) is None
    assert _parse_date("garbage") is None


def test_gem_parse_listing_maps_fields():
    c = GeMCollector(store_raw=False)
    payload = {
        "docs": [
            {
                "b_bid_number": "GEM/2026/B/9999",
                "b_category_name": "Air Conditioning System",
                "ba_official_details_deptName": "CPWD",
                "b_total_quantity_value": "25,00,000",
                "final_end_date_sort": "2026-08-01",
                "b_state": "Delhi",
            },
            {"no_id_here": True},  # should be skipped
        ]
    }
    tenders = c._parse_listing(payload)
    assert len(tenders) == 1
    t = tenders[0]
    assert t.gem_tender_id == "GEM/2026/B/9999"
    assert t.department == "CPWD"
    assert t.estimated_value == 2500000.0
    assert t.location == "Delhi"
    assert t.url.endswith("/showbidDocument/GEM/2026/B/9999")


def test_gem_dedupe():
    c = GeMCollector(store_raw=False)
    from app.collectors.base import RawTender

    items = [RawTender("A", "t1"), RawTender("A", "t1-dup"), RawTender("B", "t2")]
    out = c._dedupe(items)
    assert [t.gem_tender_id for t in out] == ["A", "B"]


def test_gem_search_handles_bot_block(monkeypatch):
    c = GeMCollector(store_raw=False)

    class FakeResp:
        status_code = 403

        def raise_for_status(self):
            pass

        def json(self):
            return {}

    monkeypatch.setattr(c.session, "get", lambda *a, **k: FakeResp())
    # 403 -> returns None, collect_new_tenders swallows it -> empty list.
    assert c.collect_new_tenders() == []
