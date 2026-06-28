"""Collector interface and the normalized tender payload."""
from __future__ import annotations

import abc
import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class RawTender:
    """Normalized tender record produced by every collector.

    Collectors are responsible for mapping their source's schema onto this
    shape so the rest of the pipeline is source-agnostic.
    """

    gem_tender_id: str
    title: str
    department: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    estimated_value: Optional[float] = None
    publication_date: Optional[dt.datetime] = None
    closing_date: Optional[dt.datetime] = None
    location: Optional[str] = None
    url: Optional[str] = None
    is_corrigendum: bool = False
    raw: dict = field(default_factory=dict)


class TenderCollector(abc.ABC):
    """Abstract collector. Concrete collectors implement the two fetch methods."""

    @abc.abstractmethod
    def collect_new_tenders(self) -> List[RawTender]:
        """Return the current page(s) of candidate tenders."""

    @abc.abstractmethod
    def collect_tender_details(self, gem_tender_id: str) -> Optional[RawTender]:
        """Fetch full detail for a single tender (or ``None`` if unavailable)."""
