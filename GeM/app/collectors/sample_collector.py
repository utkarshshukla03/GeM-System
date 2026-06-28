"""Network-free collector backed by bundled sample data."""
from __future__ import annotations

from typing import List, Optional

from app.collectors.base import RawTender, TenderCollector
from app.collectors.sample_data import sample_tenders


class SampleCollector(TenderCollector):
    """Returns bundled sample tenders. Default collector for dev/CI/tests."""

    def __init__(self, tenders: Optional[List[RawTender]] = None) -> None:
        self._tenders = tenders if tenders is not None else sample_tenders()

    def collect_new_tenders(self) -> List[RawTender]:
        return list(self._tenders)

    def collect_tender_details(self, gem_tender_id: str) -> Optional[RawTender]:
        for tender in self._tenders:
            if tender.gem_tender_id == gem_tender_id:
                return tender
        return None
