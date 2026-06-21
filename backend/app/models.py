"""SQLAlchemy ORM models matching System-Design.md.

Tables: devices, scans, events, topology_nodes, topology_edges.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


def _enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    return [m.value for m in enum_cls]


# --------------------------------------------------------------------------- #
# enums
# --------------------------------------------------------------------------- #
class DeviceType(str, enum.Enum):
    ROUTER = "router"
    SWITCH = "switch"
    PC = "pc"
    LAPTOP = "laptop"
    SMARTPHONE = "smartphone"
    PRINTER = "printer"
    SERVER = "server"
    IOT = "iot"
    UNKNOWN = "unknown"


class ScanStatus(str, enum.Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EventType(str, enum.Enum):
    SCAN_STARTED = "scan_started"
    SCAN_COMPLETED = "scan_completed"
    DEVICE_JOINED = "device_joined"
    DEVICE_LEFT = "device_left"
    TOPOLOGY_CHANGED = "topology_changed"


class NodeType(str, enum.Enum):
    INTERNET = "internet"
    GATEWAY = "gateway"
    SWITCH = "switch"
    DEVICE = "device"


# --------------------------------------------------------------------------- #
# devices
# --------------------------------------------------------------------------- #
class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (
        UniqueConstraint("mac_address", name="uq_devices_mac_address"),
        Index("ix_devices_ip_address", "ip_address"),
        Index("ix_devices_device_type", "device_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    mac_address: Mapped[str | None] = mapped_column(String(17), nullable=True)
    hostname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    vendor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    os: Mapped[str | None] = mapped_column(String(255), nullable=True)
    device_type: Mapped[DeviceType] = mapped_column(
        Enum(DeviceType, name="device_type", values_callable=_enum_values), nullable=False, default=DeviceType.UNKNOWN
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    open_ports: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    extra: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    is_gateway: Mapped[bool] = mapped_column(Integer, default=0)  # stored as 0/1
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    node: Mapped[TopologyNode | None] = relationship(
        back_populates="device", uselist=False, cascade="all, delete-orphan"
    )


# --------------------------------------------------------------------------- #
# scans
# --------------------------------------------------------------------------- #
class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    devices_found: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    devices_new: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    devices_lost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[ScanStatus] = mapped_column(
        Enum(ScanStatus, name="scan_status", values_callable=_enum_values), nullable=False, default=ScanStatus.RUNNING
    )
    subnet: Mapped[str | None] = mapped_column(String(45), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


# --------------------------------------------------------------------------- #
# events
# --------------------------------------------------------------------------- #
class Event(Base):
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_created_at", "created_at"), Index("ix_events_type", "type"))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    type: Mapped[EventType] = mapped_column(Enum(EventType, name="event_type", values_callable=_enum_values), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scans.id", ondelete="SET NULL"), nullable=True
    )


# --------------------------------------------------------------------------- #
# topology
# --------------------------------------------------------------------------- #
class TopologyNode(Base):
    __tablename__ = "topology_nodes"
    __table_args__ = (
        UniqueConstraint("device_id", name="uq_topology_nodes_device_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=True
    )
    node_type: Mapped[NodeType] = mapped_column(
        Enum(NodeType, name="node_type", values_callable=_enum_values), nullable=False, default=NodeType.DEVICE
    )
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)

    device: Mapped[Device | None] = relationship(back_populates="node")


class TopologyEdge(Base):
    __tablename__ = "topology_edges"
    __table_args__ = (
        Index("ix_topology_edges_source", "source_id"),
        Index("ix_topology_edges_target", "target_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("topology_nodes.id", ondelete="CASCADE"), nullable=False
    )
    target_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("topology_nodes.id", ondelete="CASCADE"), nullable=False
    )
