"""GET /history — paginated event timeline."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Event, EventType
from app.schemas import EventRead, PaginatedEvents

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=PaginatedEvents)
@router.get("/", response_model=PaginatedEvents, include_in_schema=False)
def list_history(
    db: Session = Depends(get_db),
    event_type: EventType | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
) -> PaginatedEvents:
    base = select(Event)
    count_stmt = select(func.count()).select_from(Event)
    if event_type is not None:
        base = base.where(Event.type == event_type)
        count_stmt = count_stmt.where(Event.type == event_type)

    total = db.execute(count_stmt).scalar_one()
    rows = (
        db.execute(
            base.order_by(Event.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return PaginatedEvents(
        items=[EventRead.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
