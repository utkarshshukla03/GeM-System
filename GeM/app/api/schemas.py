"""Pydantic response/request schemas for the API."""
from __future__ import annotations

import datetime as dt
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class TenderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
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
    status: str
    match_score: float
    matched_keywords: Optional[str] = None
    classification: Optional[str] = None
    created_at: dt.datetime
    updated_at: dt.datetime


class ChangeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    change_type: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    detected_at: dt.datetime


class TenderDetailOut(TenderOut):
    changes: List[ChangeOut] = []


class PaginatedTenders(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[TenderOut]


class HealthOut(BaseModel):
    status: str
    database: str
    collector_source: str
    tender_count: int
