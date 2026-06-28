"""Detects field-level changes between a stored tender and a fresh payload."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import List, Optional

from app.collectors.base import RawTender
from app.models.tender import ChangeType, Tender


@dataclass
class DetectedChange:
    change_type: ChangeType
    old_value: Optional[str]
    new_value: Optional[str]


def _fmt_value(v: Optional[float]) -> str:
    if v is None:
        return "N/A"
    return f"₹{v:,.0f}"


def _fmt_date(d: Optional[dt.datetime]) -> str:
    return d.strftime("%d-%b-%Y") if d else "N/A"


class ChangeDetector:
    """Compare an existing :class:`Tender` against an incoming :class:`RawTender`."""

    def detect(self, existing: Tender, incoming: RawTender) -> List[DetectedChange]:
        changes: List[DetectedChange] = []

        if _norm(existing.title) != _norm(incoming.title):
            changes.append(DetectedChange(ChangeType.TITLE, existing.title, incoming.title))

        if _norm(existing.description) != _norm(incoming.description):
            changes.append(
                DetectedChange(ChangeType.DESCRIPTION, existing.description, incoming.description)
            )

        if _norm(existing.category) != _norm(incoming.category):
            changes.append(
                DetectedChange(ChangeType.CATEGORY, existing.category, incoming.category)
            )

        # Value change.
        if incoming.estimated_value is not None and not _float_eq(
            existing.estimated_value, incoming.estimated_value
        ):
            changes.append(
                DetectedChange(
                    ChangeType.VALUE_CHANGE,
                    _fmt_value(existing.estimated_value),
                    _fmt_value(incoming.estimated_value),
                )
            )

        # Deadline change — extension vs general change captured the same way,
        # but flagged as DEADLINE_EXTENSION when the new date is later.
        if incoming.closing_date is not None and existing.closing_date != incoming.closing_date:
            changes.append(
                DetectedChange(
                    ChangeType.DEADLINE_EXTENSION,
                    _fmt_date(existing.closing_date),
                    _fmt_date(incoming.closing_date),
                )
            )

        # Corrigendum flag from the source.
        if incoming.is_corrigendum:
            changes.append(
                DetectedChange(ChangeType.CORRIGENDUM, None, "Corrigendum issued")
            )

        return changes


def _norm(value: Optional[str]) -> str:
    return (value or "").strip().lower()


def _float_eq(a: Optional[float], b: Optional[float], tol: float = 0.01) -> bool:
    if a is None or b is None:
        return a == b
    return abs(a - b) <= tol
