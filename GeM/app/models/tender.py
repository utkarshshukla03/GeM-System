"""SQLAlchemy ORM models for tenders, change history and notifications."""
from __future__ import annotations

import datetime as dt
import enum
from typing import List, Optional

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class TenderStatus(str, enum.Enum):
    NEW = "new"
    OPEN = "open"
    UPDATED = "updated"
    CLOSED = "closed"


class ChangeType(str, enum.Enum):
    TITLE = "title"
    DESCRIPTION = "description"
    CATEGORY = "category"
    CORRIGENDUM = "corrigendum"
    DEADLINE_EXTENSION = "deadline_extension"
    VALUE_CHANGE = "value_change"


class NotificationType(str, enum.Enum):
    NEW_TENDER = "new_tender"
    UPDATE = "update"
    CORRIGENDUM = "corrigendum"
    DEADLINE_EXTENSION = "deadline_extension"
    VALUE_CHANGE = "value_change"
    WEEKLY_REPORT = "weekly_report"


class Tender(Base):
    __tablename__ = "tenders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gem_tender_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(1024))
    department: Mapped[Optional[str]] = mapped_column(String(512), default=None)
    category: Mapped[Optional[str]] = mapped_column(String(256), default=None)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    estimated_value: Mapped[Optional[float]] = mapped_column(Float, default=None)
    publication_date: Mapped[Optional[dt.datetime]] = mapped_column(DateTime, default=None)
    closing_date: Mapped[Optional[dt.datetime]] = mapped_column(DateTime, default=None)
    location: Mapped[Optional[str]] = mapped_column(String(256), default=None)
    url: Mapped[Optional[str]] = mapped_column(String(1024), default=None)
    status: Mapped[TenderStatus] = mapped_column(
        Enum(TenderStatus), default=TenderStatus.NEW
    )
    match_score: Mapped[float] = mapped_column(Float, default=0.0)
    matched_keywords: Mapped[Optional[str]] = mapped_column(Text, default=None)
    classification: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow
    )

    changes: Mapped[List["TenderChange"]] = relationship(
        back_populates="tender", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="tender", cascade="all, delete-orphan"
    )


class TenderChange(Base):
    __tablename__ = "tender_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tender_id: Mapped[int] = mapped_column(
        ForeignKey("tenders.id", ondelete="CASCADE"), index=True
    )
    change_type: Mapped[ChangeType] = mapped_column(Enum(ChangeType))
    old_value: Mapped[Optional[str]] = mapped_column(Text, default=None)
    new_value: Mapped[Optional[str]] = mapped_column(Text, default=None)
    detected_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)

    tender: Mapped["Tender"] = relationship(back_populates="changes")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint(
            "tender_id", "notification_type", "dedupe_key", name="uq_notification"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tender_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("tenders.id", ondelete="CASCADE"), index=True, default=None
    )
    notification_type: Mapped[NotificationType] = mapped_column(Enum(NotificationType))
    # Distinguishes repeat notifications of the same type on the same tender
    # (e.g. two separate deadline extensions). Empty string for one-shot types.
    dedupe_key: Mapped[str] = mapped_column(String(128), default="")
    sent_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utcnow)

    tender: Mapped[Optional["Tender"]] = relationship(back_populates="notifications")
