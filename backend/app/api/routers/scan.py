"""POST /scan — trigger a network scan."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Scan
from app.schemas import ScanRead, ScanRequest, ScanResponse
from app.services.scan_service import ScanInProgressError, scan_service

router = APIRouter(prefix="/scan", tags=["scan"])


@router.post("", response_model=ScanResponse, status_code=status.HTTP_202_ACCEPTED)
@router.post("/", response_model=ScanResponse, status_code=status.HTTP_202_ACCEPTED, include_in_schema=False)
async def start_scan(payload: ScanRequest = ScanRequest()) -> ScanResponse:
    try:
        scan_id = await scan_service.run_scan(subnet=payload.subnet, deep=payload.deep)
        return ScanResponse(scan_id=scan_id, status="started", subnet=payload.subnet)
    except ScanInProgressError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get("/status", response_model=ScanResponse)
async def scan_status() -> ScanResponse:
    return ScanResponse(
        scan_id=scan_service._current_scan_id,  # noqa: SLF001 (read-only status peek)
        status="running" if scan_service.is_busy else "idle",
    )


@router.get("/history", response_model=list[ScanRead], tags=["history"])
def scan_history(
    db: Session = Depends(get_db),
    limit: int = 50,
) -> list[Scan]:
    return list(
        db.query(Scan).order_by(Scan.started_at.desc()).limit(limit).all()
    )
