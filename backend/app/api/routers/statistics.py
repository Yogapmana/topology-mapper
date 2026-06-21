"""GET /statistics — aggregated dashboard counters."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Device, Scan, ScanStatus
from app.schemas import Statistics

router = APIRouter(prefix="/statistics", tags=["statistics"])


@router.get("", response_model=Statistics)
@router.get("/", response_model=Statistics, include_in_schema=False)
def get_statistics(db: Session = Depends(get_db)) -> Statistics:
    total = db.execute(select(func.count()).select_from(Device)).scalar_one()

    cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.offline_after_seconds)
    online = db.execute(
        select(func.count()).select_from(Device).where(Device.last_seen >= cutoff)
    ).scalar_one()

    type_rows = db.execute(
        select(Device.device_type, func.count())
        .group_by(Device.device_type)
    ).all()
    by_type = {(t.value if hasattr(t, "value") else t): c for (t, c) in type_rows}

    last_scan = db.execute(
        select(Scan).where(Scan.status == ScanStatus.COMPLETED).order_by(Scan.finished_at.desc()).limit(1)
    ).scalars().first()

    return Statistics(
        total_devices=total,
        online_devices=online,
        by_type=by_type,
        last_scan_at=last_scan.finished_at if last_scan else None,
        last_scan_devices=last_scan.devices_found if last_scan else None,
    )
