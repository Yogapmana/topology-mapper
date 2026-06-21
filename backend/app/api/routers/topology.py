"""GET /topology — return the current network graph."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Device
from app.schemas import Topology, TopologyEdgeOut, TopologyNodeOut, NodeType
from app.topology.builder import build_topology

router = APIRouter(prefix="/topology", tags=["topology"])


@router.get("", response_model=Topology)
@router.get("/", response_model=Topology, include_in_schema=False)
def get_topology(db: Session = Depends(get_db)) -> Topology:
    devices = list(db.query(Device).all())
    gateway = next((d for d in devices if d.is_gateway), None)
    gateway_ip = gateway.ip_address if gateway else None
    return build_topology(devices, gateway_ip=gateway_ip)
