"""GET /devices and GET /devices/{id}."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Device, DeviceType
from app.schemas import DeviceRead

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceRead])
@router.get("/", response_model=list[DeviceRead], include_in_schema=False)
def list_devices(
    db: Session = Depends(get_db),
    search: str | None = Query(None, description="Filter by ip/mac/hostname/vendor"),
    device_type: DeviceType | None = Query(None),
    online: bool | None = Query(None, description="Only devices seen recently"),
    limit: int = Query(1000, ge=1, le=5000),
    offset: int = Query(0, ge=0),
) -> list[Device]:
    stmt = select(Device)
    if search:
        like = f"%{search}%"
        stmt = stmt.where(
            or_(
                Device.ip_address.ilike(like),
                Device.mac_address.ilike(like),
                Device.hostname.ilike(like),
                Device.vendor.ilike(like),
            )
        )
    if device_type is not None:
        stmt = stmt.where(Device.device_type == device_type)
    if online is True:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.offline_after_seconds)
        stmt = stmt.where(Device.last_seen >= cutoff)
    stmt = stmt.order_by(Device.ip_address).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars().all())


@router.get("/{device_id}", response_model=DeviceRead)
def get_device(device_id: uuid.UUID, db: Session = Depends(get_db)) -> Device:
    dev = db.get(Device, device_id)
    if dev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return dev
