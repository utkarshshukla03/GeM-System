"""Live GeM (bidplus) collector.

IMPORTANT — operational note
----------------------------
GeM does not publish a documented, open public API for bid listings, and the
``bidplus.gem.gov.in`` search endpoint is protected (CSRF token + cookies, and
at times CAPTCHA/bot mitigation). This collector implements the documented bid
search POST flow with polite rate-limiting and retries, and degrades gracefully
when the portal blocks programmatic access.

If/when GeM access proves insufficient, the recommended fallbacks are:
  * the Central Public Procurement Portal (eprocure.gov.in) RSS/listing, or
  * an authenticated GeM seller session.

The parsing layer is isolated in :meth:`_parse_listing` so it can be adapted to
markup changes without touching the request/retry machinery.
"""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path
from typing import List, Optional

import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.collectors.base import RawTender, TenderCollector
from app.config.settings import get_settings
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

_RAW_DIR = Path("data/raw")


class GeMCollector(TenderCollector):
    """Collects HVAC tenders from the live GeM bid portal."""

    SEARCH_PATH = "/all-bids-data"

    def __init__(
        self,
        base_url: Optional[str] = None,
        keywords: Optional[List[str]] = None,
        store_raw: bool = True,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.gem_base_url).rstrip("/")
        self.timeout = settings.collector_timeout
        self.max_retries = settings.collector_max_retries
        self.rate_limit = settings.collector_rate_limit_seconds
        self.store_raw = store_raw
        self.keywords = keywords or ["air conditioning", "hvac", "chiller", "refrigeration"]
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (compatible; GeM-HVAC-Monitor/1.0; "
                    "+https://github.com/)"
                ),
                "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
            }
        )

    # --- public API ------------------------------------------------------
    def collect_new_tenders(self) -> List[RawTender]:
        results: List[RawTender] = []
        for keyword in self.keywords:
            try:
                payload = self._search(keyword)
            except Exception as exc:  # network/parse failures are non-fatal
                logger.warning("GeM search failed for %r: %s", keyword, exc)
                continue
            if payload is None:
                continue
            self._maybe_store_raw(keyword, payload)
            results.extend(self._parse_listing(payload))
            time.sleep(self.rate_limit)  # be polite between keyword queries

        return self._dedupe(results)

    def collect_tender_details(self, gem_tender_id: str) -> Optional[RawTender]:
        # The listing already carries enough detail for our pipeline; a detail
        # fetch would go here if richer fields are needed.
        return None

    # --- internals -------------------------------------------------------
    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=20),
        retry=retry_if_exception_type(requests.RequestException),
    )
    def _search(self, keyword: str) -> Optional[dict]:
        url = f"{self.base_url}{self.SEARCH_PATH}"
        params = {"searchBid": keyword, "page": 1}
        resp = self.session.get(url, params=params, timeout=self.timeout)
        if resp.status_code in (403, 429, 503):
            logger.warning(
                "GeM returned %s for %r (likely bot mitigation/rate limit)",
                resp.status_code,
                keyword,
            )
            return None
        resp.raise_for_status()
        try:
            return resp.json()
        except json.JSONDecodeError:
            logger.warning("GeM response for %r was not JSON; portal markup changed?", keyword)
            return None

    def _parse_listing(self, payload: dict) -> List[RawTender]:
        """Map a GeM search payload onto :class:`RawTender` records.

        Defensive: GeM's JSON shape varies; we probe a few known container keys.
        """
        docs = (
            payload.get("response", {}).get("response", {}).get("docs")
            or payload.get("docs")
            or payload.get("bids")
            or []
        )
        tenders: List[RawTender] = []
        for doc in docs:
            bid_no = doc.get("b_bid_number") or doc.get("bid_no") or doc.get("id")
            if not bid_no:
                continue
            tenders.append(
                RawTender(
                    gem_tender_id=str(bid_no),
                    title=doc.get("b_category_name") or doc.get("title") or str(bid_no),
                    department=doc.get("ba_official_details_deptName")
                    or doc.get("department"),
                    category=doc.get("b_category_name") or doc.get("category"),
                    description=doc.get("b_category_name") or doc.get("description"),
                    estimated_value=_to_float(doc.get("b_total_quantity_value")),
                    publication_date=_parse_date(doc.get("final_start_date_sort")),
                    closing_date=_parse_date(doc.get("final_end_date_sort")),
                    location=doc.get("b_state") or doc.get("location"),
                    url=f"{self.base_url}/showbidDocument/{bid_no}",
                    raw=doc,
                )
            )
        return tenders

    def _maybe_store_raw(self, keyword: str, payload: dict) -> None:
        if not self.store_raw:
            return
        try:
            _RAW_DIR.mkdir(parents=True, exist_ok=True)
            safe = keyword.replace(" ", "_")
            (_RAW_DIR / f"gem_{safe}.json").write_text(
                json.dumps(payload)[:2_000_000], encoding="utf-8"
            )
        except OSError as exc:
            logger.debug("Could not store raw response: %s", exc)

    @staticmethod
    def _dedupe(tenders: List[RawTender]) -> List[RawTender]:
        seen = set()
        out = []
        for t in tenders:
            if t.gem_tender_id in seen:
                continue
            seen.add(t.gem_tender_id)
            out.append(t)
        return out


def _to_float(value) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", "").replace("₹", "").strip())
    except (ValueError, TypeError):
        return None


def _parse_date(value) -> Optional[dt.datetime]:
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(str(value), fmt)
        except ValueError:
            continue
    return None
