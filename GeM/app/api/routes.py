"""API route handlers."""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import (
    HealthOut,
    PaginatedTenders,
    TenderDetailOut,
    TenderOut,
)
from app.config.settings import get_settings, get_yaml_config
from app.database.session import get_db
from app.models.tender import Tender, TenderStatus
from app.repositories.tender_repository import TenderRepository

router = APIRouter()


@router.get("/health", response_model=HealthOut, tags=["system"])
def health(db: Session = Depends(get_db)) -> HealthOut:
    try:
        count = int(db.scalar(select(func.count()).select_from(Tender)) or 0)
        db_status = "ok"
    except Exception as exc:  # pragma: no cover - defensive
        count = 0
        db_status = f"error: {exc}"
    return HealthOut(
        status="ok",
        database=db_status,
        collector_source=get_settings().collector_source,
        tender_count=count,
    )


def _paginate(repo: TenderRepository, *, limit, offset, sort_by, descending, **filters) -> PaginatedTenders:
    total = repo.count(**filters)
    items = repo.list(limit=limit, offset=offset, sort_by=sort_by, descending=descending, **filters)
    return PaginatedTenders(
        total=total,
        limit=limit,
        offset=offset,
        items=[TenderOut.model_validate(t) for t in items],
    )


@router.get("/tenders", response_model=PaginatedTenders, tags=["tenders"])
def list_tenders(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status: Optional[str] = None,
    department: Optional[str] = None,
    category: Optional[str] = None,
    location: Optional[str] = None,
    search: Optional[str] = None,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
    closing_before: Optional[dt.datetime] = None,
    sort_by: str = Query("created_at"),
    descending: bool = True,
) -> PaginatedTenders:
    repo = TenderRepository(db)
    return _paginate(
        repo,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        descending=descending,
        status=status,
        department=department,
        category=category,
        location=location,
        search=search,
        min_value=min_value,
        max_value=max_value,
        closing_before=closing_before,
    )


@router.get("/tenders/new", response_model=PaginatedTenders, tags=["tenders"])
def list_new_tenders(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> PaginatedTenders:
    repo = TenderRepository(db)
    return _paginate(
        repo, limit=limit, offset=offset, sort_by="created_at",
        descending=True, status=TenderStatus.NEW.value,
    )


@router.get("/tenders/hvac", response_model=PaginatedTenders, tags=["tenders"])
def list_hvac_tenders(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> PaginatedTenders:
    """All stored tenders — every persisted tender already passed the HVAC filter,
    sorted by match score."""
    repo = TenderRepository(db)
    return _paginate(
        repo, limit=limit, offset=offset, sort_by="match_score", descending=True,
    )


@router.get("/tenders/updated", response_model=PaginatedTenders, tags=["tenders"])
def list_updated_tenders(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> PaginatedTenders:
    repo = TenderRepository(db)
    return _paginate(
        repo, limit=limit, offset=offset, sort_by="updated_at",
        descending=True, status=TenderStatus.UPDATED.value,
    )


@router.get("/tenders/{tender_id}", response_model=TenderDetailOut, tags=["tenders"])
def get_tender(tender_id: int, db: Session = Depends(get_db)) -> TenderDetailOut:
    tender = TenderRepository(db).get_by_id(tender_id)
    if tender is None:
        raise HTTPException(status_code=404, detail="Tender not found")
    return TenderDetailOut.model_validate(tender)


@router.get("/reports/latest", tags=["reports"])
def latest_report():
    output_dir = Path(get_yaml_config().get("report", {}).get("output_dir", "./reports_output"))
    if not output_dir.exists():
        raise HTTPException(status_code=404, detail="No reports generated yet")
    xlsx_files = sorted(output_dir.glob("weekly_report_*.xlsx"))
    if not xlsx_files:
        raise HTTPException(status_code=404, detail="No reports generated yet")
    latest = xlsx_files[-1]
    return FileResponse(
        path=str(latest),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=latest.name,
    )
