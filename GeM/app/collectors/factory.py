"""Collector factory — selects a collector based on configuration."""
from __future__ import annotations

from app.collectors.base import TenderCollector
from app.config.settings import get_settings
from app.utils.logging_config import get_logger

logger = get_logger(__name__)


def get_collector() -> TenderCollector:
    source = get_settings().collector_source.lower()
    if source == "gem":
        from app.collectors.gem_collector import GeMCollector

        logger.info("Using live GeM collector")
        return GeMCollector()
    # Default: sample (network-free, deterministic).
    from app.collectors.sample_collector import SampleCollector

    logger.info("Using sample collector (set COLLECTOR_SOURCE=gem for live data)")
    return SampleCollector()
