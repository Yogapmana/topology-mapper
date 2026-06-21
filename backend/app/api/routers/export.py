"""GET /export — export the topology graph as JSON (PNG/SVG are client-side)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Device
from app.topology.builder import build_topology

router = APIRouter(prefix="/export", tags=["export"])


@router.get("")
@router.get("/", include_in_schema=False)
def export_topology(
    format: str = Query("json", pattern="^(json)$"),
    db: Session = Depends(get_db),
):
    if format != "json":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Server-side export supports JSON only. PNG/SVG are rendered client-side.",
        )
    devices = list(db.query(Device).all())
    gateway = next((d for d in devices if d.is_gateway), None)
    gateway_ip = gateway.ip_address if gateway else None
    topo = build_topology(devices, gateway_ip=gateway_ip)
    payload = topo.model_dump(mode="json")
    headers = {"Content-Disposition": 'attachment; filename="topology.json"'}
    return JSONResponse(content=payload, headers=headers)
