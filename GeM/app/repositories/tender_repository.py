"""Data-access layer for tenders, changes and notifications."""
from __future__ import annotations

import datetime as dt
from typing import List, Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.tender import (
    ChangeType,
    Notification,
    NotificationType,
    Tender,
)


class TenderRepository:
    """All tender persistence flows through this repository."""

    def __init__(self, session: Session) -> None:
        self.session = session

    # --- Tenders ---------------------------------------------------------
    def get_by_gem_id(self, gem_tender_id: str) -> Optional[Tender]:
        stmt = select(Tender).where(Tender.gem_tender_id == gem_tender_id)
        return self.session.scalar(stmt)

    def get_by_id(self, tender_id: int) -> Optional[Tender]:
        return self.session.get(Tender, tender_id)

    def add(self, tender: Tender) -> Tender:
        self.session.add(tender)
        self.session.flush()
        return tender

    def list(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        status: Optional[str] = None,
        department: Optional[str] = None,
        category: Optional[str] = None,
        location: Optional[str] = None,
        search: Optional[str] = None,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None,
        closing_before: Optional[dt.datetime] = None,
        sort_by: str = "created_at",
        descending: bool = True,
    ) -> List[Tender]:
        stmt = select(Tender)
        stmt = self._apply_filters(
            stmt,
            status=status,
            department=department,
            category=category,
            location=location,
            search=search,
            min_value=min_value,
            max_value=max_value,
            closing_before=closing_before,
        )
        sort_col = getattr(Tender, sort_by, Tender.created_at)
        stmt = stmt.order_by(sort_col.desc() if descending else sort_col.asc())
        stmt = stmt.limit(limit).offset(offset)
        return list(self.session.scalars(stmt).all())

    def count(
        self,
        *,
        status: Optional[str] = None,
        department: Optional[str] = None,
        category: Optional[str] = None,
        location: Optional[str] = None,
        search: Optional[str] = None,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None,
        closing_before: Optional[dt.datetime] = None,
    ) -> int:
        stmt = select(func.count()).select_from(Tender)
        stmt = self._apply_filters(
            stmt,
            status=status,
            department=department,
            category=category,
            location=location,
            search=search,
            min_value=min_value,
            max_value=max_value,
            closing_before=closing_before,
        )
        return int(self.session.scalar(stmt) or 0)

    def _apply_filters(
        self,
        stmt,
        *,
        status,
        department,
        category,
        location,
        search,
        min_value,
        max_value,
        closing_before,
    ):
        if status:
            stmt = stmt.where(Tender.status == status)
        if department:
            stmt = stmt.where(Tender.department.ilike(f"%{department}%"))
        if category:
            stmt = stmt.where(Tender.category.ilike(f"%{category}%"))
        if location:
            stmt = stmt.where(Tender.location.ilike(f"%{location}%"))
        if search:
            like = f"%{search}%"
            stmt = stmt.where(
                Tender.title.ilike(like) | Tender.description.ilike(like)
            )
        if min_value is not None:
            stmt = stmt.where(Tender.estimated_value >= min_value)
        if max_value is not None:
            stmt = stmt.where(Tender.estimated_value <= max_value)
        if closing_before is not None:
            stmt = stmt.where(Tender.closing_date <= closing_before)
        return stmt

    def created_since(self, since: dt.datetime) -> List[Tender]:
        stmt = select(Tender).where(Tender.created_at >= since)
        return list(self.session.scalars(stmt).all())

    def updated_since(self, since: dt.datetime) -> List[Tender]:
        stmt = (
            select(Tender)
            .where(Tender.updated_at >= since)
            .where(Tender.updated_at > Tender.created_at)
        )
        return list(self.session.scalars(stmt).all())

    def upcoming_closing(self, before: dt.datetime) -> List[Tender]:
        stmt = (
            select(Tender)
            .where(Tender.closing_date.is_not(None))
            .where(Tender.closing_date <= before)
            .order_by(Tender.closing_date.asc())
        )
        return list(self.session.scalars(stmt).all())

    def top_departments(self, limit: int = 10) -> Sequence:
        stmt = (
            select(Tender.department, func.count().label("n"))
            .where(Tender.department.is_not(None))
            .group_by(Tender.department)
            .order_by(func.count().desc())
            .limit(limit)
        )
        return self.session.execute(stmt).all()

    # --- Notifications ---------------------------------------------------
    def notification_exists(
        self,
        tender_id: int,
        notification_type: NotificationType,
        dedupe_key: str = "",
    ) -> bool:
        stmt = select(func.count()).select_from(Notification).where(
            Notification.tender_id == tender_id,
            Notification.notification_type == notification_type,
            Notification.dedupe_key == dedupe_key,
        )
        return bool(self.session.scalar(stmt))

    def record_notification(
        self,
        tender_id: Optional[int],
        notification_type: NotificationType,
        dedupe_key: str = "",
    ) -> Notification:
        notification = Notification(
            tender_id=tender_id,
            notification_type=notification_type,
            dedupe_key=dedupe_key,
        )
        self.session.add(notification)
        self.session.flush()
        return notification

    # --- Changes ---------------------------------------------------------
    def changes_since(self, since: dt.datetime, change_type: Optional[ChangeType] = None):
        from app.models.tender import TenderChange

        stmt = select(TenderChange).where(TenderChange.detected_at >= since)
        if change_type is not None:
            stmt = stmt.where(TenderChange.change_type == change_type)
        return list(self.session.scalars(stmt).all())
