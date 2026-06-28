"""Bundled sample tenders.

Used by :class:`SampleCollector` so the entire pipeline (filter -> classify ->
persist -> detect changes -> notify -> report) is runnable and testable with no
network access. Mirrors the shape of real GeM bid listings.
"""
from __future__ import annotations

import datetime as dt
from typing import List

from app.collectors.base import RawTender


def _d(s: str) -> dt.datetime:
    return dt.datetime.strptime(s, "%Y-%m-%d")


def sample_tenders() -> List[RawTender]:
    return [
        RawTender(
            gem_tender_id="GEM/2026/B/0012345",
            title="Supply, Installation, Testing and Commissioning of VRF System",
            department="Central Public Works Department",
            category="Air Conditioning",
            description=(
                "SITC of VRF air conditioning system including indoor and "
                "outdoor units, refrigerant piping and commissioning."
            ),
            estimated_value=4_500_000,
            publication_date=_d("2026-06-20"),
            closing_date=_d("2026-07-15"),
            location="Delhi",
            url="https://bidplus.gem.gov.in/showbidDocument/0012345",
        ),
        RawTender(
            gem_tender_id="GEM/2026/B/0012346",
            title="Annual Maintenance Contract for Central Air Conditioning Plant",
            department="AIIMS New Delhi",
            category="Maintenance",
            description="Comprehensive AMC of centralized air conditioning and chillers.",
            estimated_value=2_200_000,
            publication_date=_d("2026-06-21"),
            closing_date=_d("2026-07-10"),
            location="Delhi",
            url="https://bidplus.gem.gov.in/showbidDocument/0012346",
        ),
        RawTender(
            gem_tender_id="GEM/2026/B/0012347",
            title="Procurement of Walk-in Cooler and Cold Storage Room",
            department="Food Corporation of India",
            category="Refrigeration",
            description="Supply and installation of walk in cooler and cold storage.",
            estimated_value=6_800_000,
            publication_date=_d("2026-06-19"),
            closing_date=_d("2026-07-20"),
            location="Punjab",
            url="https://bidplus.gem.gov.in/showbidDocument/0012347",
        ),
        RawTender(
            gem_tender_id="GEM/2026/B/0012348",
            title="Supply of Office Stationery and Printer Cartridges",
            department="Ministry of Finance",
            category="Office Supplies",
            description="Bulk procurement of A4 paper, pens and printer cartridges.",
            estimated_value=150_000,
            publication_date=_d("2026-06-22"),
            closing_date=_d("2026-07-05"),
            location="Delhi",
            url="https://bidplus.gem.gov.in/showbidDocument/0012348",
        ),
        RawTender(
            gem_tender_id="GEM/2026/B/0012349",
            title="Installation of Air Cooled Water Chillers and Cooling Towers",
            department="Indian Railways",
            category="Cooling Systems",
            description="Air cooled chiller package with cooling tower and pumps.",
            estimated_value=12_500_000,
            publication_date=_d("2026-06-18"),
            closing_date=_d("2026-07-25"),
            location="Maharashtra",
            url="https://bidplus.gem.gov.in/showbidDocument/0012349",
        ),
    ]
