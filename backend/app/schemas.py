"""Pydantic request/response schemas mirroring the API contract in System-Design.md."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import DeviceType, EventType, NodeType, ScanStatus


# --------------------------------------------------------------------------- #
# device
# --------------------------------------------------------------------------- #
class DeviceBase(BaseModel):
    ip_address: str
    mac_address: str | None = None
    hostname: str | None = None
    vendor: str | None = None
    os: str | None = None
    device_type: DeviceType = DeviceType.UNKNOWN
    confidence: float = 0.0
    open_ports: list[int] = Field(default_factory=list)


class DeviceRead(DeviceBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_gateway: bool
    first_seen: datetime
    last_seen: datetime


# --------------------------------------------------------------------------- #
# scan
# --------------------------------------------------------------------------- #
class ScanRequest(BaseModel):
    subnet: str | None = Field(
        default=None, description="CIDR to scan. If omitted, the local subnet is auto-detected."
    )
    deep: bool = Field(default=True, description="Run OS fingerprinting + SNMP (slower). Set false for a quick scan.")


class ScanResponse(BaseModel):
    scan_id: uuid.UUID | None = None
    status: str
    subnet: str | None = None


class ScanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    started_at: datetime
    finished_at: datetime | None
    devices_found: int
    devices_new: int
    devices_lost: int
    status: ScanStatus
    subnet: str | None = None
    error: str | None = None


# --------------------------------------------------------------------------- #
# event / history
# --------------------------------------------------------------------------- #
class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: EventType
    payload: dict
    created_at: datetime
    scan_id: uuid.UUID | None = None


class PaginatedEvents(BaseModel):
    items: list[EventRead]
    total: int
    page: int
    page_size: int


# --------------------------------------------------------------------------- #
# statistics
# --------------------------------------------------------------------------- #
class Statistics(BaseModel):
    total_devices: int
    online_devices: int
    by_type: dict[str, int]
    last_scan_at: datetime | None = None
    last_scan_devices: int | None = None


# --------------------------------------------------------------------------- #
# topology
# --------------------------------------------------------------------------- #
class TopologyNodeOut(BaseModel):
    id: str
    device_id: str | None = None
    node_type: NodeType
    label: str
    data: dict = Field(default_factory=dict)


class TopologyEdgeOut(BaseModel):
    id: str
    source: str
    target: str
    data: dict = Field(default_factory=dict)


class Topology(BaseModel):
    nodes: list[TopologyNodeOut]
    edges: list[TopologyEdgeOut]
    generated_at: datetime
