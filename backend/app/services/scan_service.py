"""Scan service — orchestrates a full scan lifecycle:

discover → enrich → persist devices → diff join/leave → rebuild topology →
write events → broadcast WebSocket notifications.

Runs the blocking discovery pipeline in a worker thread and serializes scans
with an async lock so only one scan is active at a time.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.discovery.orchestrator import HostFact, detect_network, discover
from app.models import (
    Device,
    DeviceType,
    Event,
    EventType,
    NodeType,
    Scan,
    ScanStatus,
    TopologyEdge,
    TopologyNode,
)
from app.topology.builder import build_topology
from app.websocket.manager import manager as ws_manager

log = logging.getLogger(__name__)


class ScanInProgressError(RuntimeError):
    """Raised when a scan is requested while another is still running."""


class ScanService:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._current_scan_id: uuid.UUID | None = None

    @property
    def is_busy(self) -> bool:
        return self._current_scan_id is not None

    async def run_scan(self, subnet: str | None = None, deep: bool = True) -> uuid.UUID:
        """Start a scan. Returns the scan id immediately; runs in background."""
        async with self._lock:
            if self._current_scan_id is not None:
                raise ScanInProgressError("A scan is already running")
            scan_id = uuid.uuid4()
            self._current_scan_id = scan_id

        # Kick off the blocking work in a background task.
        asyncio.create_task(self._scan_worker(scan_id, subnet, deep))
        return scan_id

    # ------------------------------------------------------------------ #
    # worker
    # ------------------------------------------------------------------ #
    async def _scan_worker(self, scan_id: uuid.UUID, subnet: str | None, deep: bool) -> None:
        loop = asyncio.get_running_loop()
        try:
            await ws_manager.broadcast(
                EventType.SCAN_STARTED.value,
                {"scan_id": str(scan_id), "subnet": subnet, "deep": deep},
            )
            # Detect network first (fast, can run on loop).
            network = await loop.run_in_executor(None, detect_network, subnet)

            # Discover + enrich off-thread so the loop stays free.
            facts: list[HostFact] = await loop.run_in_executor(
                None, discover, network, deep
            )

            # Persist + diff + topology in a DB session.
            summary = await loop.run_in_executor(
                None, self._persist_scan, scan_id, network.gateway, facts
            )

            await ws_manager.broadcast(
                EventType.SCAN_COMPLETED.value,
                {
                    "scan_id": str(scan_id),
                    "subnet": network.cidr,
                    "devices_found": summary["devices_found"],
                    "devices_new": summary["devices_new"],
                    "devices_lost": summary["devices_lost"],
                },
            )
            for dev_id in summary["joined_ids"]:
                await ws_manager.broadcast(
                    EventType.DEVICE_JOINED.value,
                    {"device_id": str(dev_id), "scan_id": str(scan_id)},
                )
            for dev_id in summary["left_ids"]:
                await ws_manager.broadcast(
                    EventType.DEVICE_LEFT.value,
                    {"device_id": str(dev_id), "scan_id": str(scan_id)},
                )
            await ws_manager.broadcast(
                EventType.TOPOLOGY_CHANGED.value,
                {"scan_id": str(scan_id), "timestamp": datetime.now(timezone.utc).isoformat()},
            )
        except Exception as exc:  # pragma: no cover
            log.exception("Scan %s failed", scan_id)
            self._mark_failed(scan_id, str(exc))
            await ws_manager.broadcast(
                EventType.SCAN_COMPLETED.value,
                {"scan_id": str(scan_id), "status": "failed", "error": str(exc)},
            )
        finally:
            async with self._lock:
                if self._current_scan_id == scan_id:
                    self._current_scan_id = None

    # ------------------------------------------------------------------ #
    # persistence
    # ------------------------------------------------------------------ #
    def _persist_scan(
        self, scan_id: uuid.UUID, gateway_ip: str | None, facts: list[HostFact]
    ) -> dict[str, Any]:
        db: Session = SessionLocal()
        started = datetime.now(timezone.utc)
        try:
            scan = Scan(id=scan_id, started_at=started, status=ScanStatus.RUNNING, subnet=None)
            db.add(scan)
            db.flush()

            # Previously-seen MACs (only "online" = seen recently).
            prev_online = self._previous_online_macs(db)

            now = datetime.now(timezone.utc)
            seen_macs: set[str] = set()
            upserted: list[uuid.UUID] = []
            for fact in facts:
                mac = (fact.mac or "").upper() or None
                seen_macs.add(mac) if mac else None
                dev = self._upsert_device(db, fact, gateway_ip, now)
                upserted.append(dev.id)

            # Determine joined/left by MAC set difference.
            joined_macs = {m for m in seen_macs if m and m not in prev_online}
            left_macs = {m for m in prev_online if m not in seen_macs}

            joined_ids = self._ids_for_macs(db, joined_macs)
            left_ids = self._ids_for_macs(db, left_macs)

            # Devices not seen this scan keep their row but their last_seen is
            # no longer fresh, so they naturally fall out of "online" state
            # (online = last_seen within offline_after_seconds).

            # Rebuild topology from all known devices (online + recent).
            devices = self._recent_devices(db)
            gateway = next((d for d in devices if d.is_gateway), None)
            topo = build_topology(devices, gateway_ip=gateway_ip)
            self._rebuild_topology(db, topo)

            # Events.
            db.add(Event(
                type=EventType.SCAN_COMPLETED,
                payload={
                    "devices_found": len(facts),
                    "devices_new": len(joined_macs),
                    "devices_lost": len(left_macs),
                },
                scan_id=scan_id,
            ))
            for did in joined_ids:
                db.add(Event(type=EventType.DEVICE_JOINED, payload={"device_id": str(did)}, scan_id=scan_id))
            for did in left_ids:
                db.add(Event(type=EventType.DEVICE_LEFT, payload={"device_id": str(did)}, scan_id=scan_id))
            if joined_ids or left_ids:
                db.add(Event(type=EventType.TOPOLOGY_CHANGED, payload={}, scan_id=scan_id))

            scan.status = ScanStatus.COMPLETED
            scan.finished_at = datetime.now(timezone.utc)
            scan.devices_found = len(facts)
            scan.devices_new = len(joined_macs)
            scan.devices_lost = len(left_macs)
            scan.subnet = next((f.ip for f in facts), None)
            db.commit()

            return {
                "devices_found": len(facts),
                "devices_new": len(joined_macs),
                "devices_lost": len(left_macs),
                "joined_ids": joined_ids,
                "left_ids": left_ids,
            }
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _upsert_device(
        self, db: Session, fact: HostFact, gateway_ip: str | None, now: datetime
    ) -> Device:
        mac = (fact.mac or "").upper() or None
        dev: Device | None = None
        if mac:
            dev = db.scalar(select(Device).where(Device.mac_address == mac))
        if dev is None:
            # Fall back to IP if no MAC and no existing row.
            dev = db.scalar(select(Device).where(Device.ip_address == fact.ip))
        if dev is None:
            dev = Device(
                ip_address=fact.ip,
                mac_address=mac,
                first_seen=now,
            )
            db.add(dev)
            db.flush()
        dev.ip_address = fact.ip
        if mac:
            dev.mac_address = mac
        dev.hostname = fact.hostname
        dev.vendor = fact.vendor
        dev.os = fact.os
        try:
            dev.device_type = DeviceType(fact.device_type)
        except ValueError:
            dev.device_type = DeviceType.UNKNOWN
        dev.confidence = float(fact.confidence)
        dev.open_ports = list(fact.open_ports)
        dev.is_gateway = 1 if (fact.is_gateway or (gateway_ip and fact.ip == gateway_ip)) else 0
        dev.last_seen = now
        extra = dict(dev.extra or {})
        extra["snmp_available"] = fact.snmp_available
        extra["bridge_macs"] = list(fact.bridge_macs)
        dev.extra = extra
        db.flush()
        return dev

    def _previous_online_macs(self, db: Session) -> set[str]:
        from datetime import timedelta

        from app.config import settings as cfg

        cutoff_dt = datetime.now(timezone.utc) - timedelta(seconds=cfg.offline_after_seconds)
        rows = db.execute(
            select(Device.mac_address).where(
                Device.mac_address.is_not(None),
                Device.last_seen >= cutoff_dt,
            )
        ).scalars().all()
        return {m.upper() for m in rows if m}

    def _recent_devices(self, db: Session) -> list[Device]:
        return list(db.execute(select(Device)).scalars().all())

    def _ids_for_macs(self, db: Session, macs: set[str]) -> list[uuid.UUID]:
        if not macs:
            return []
        rows = db.execute(
            select(Device.id).where(Device.mac_address.in_(macs))
        ).scalars().all()
        return list(rows)

    def _rebuild_topology(self, db: Session, topo) -> None:
        # Wipe existing graph and rebuild from the computed topology.
        db.query(TopologyEdge).delete(synchronize_session=False)
        db.query(TopologyNode).delete(synchronize_session=False)
        db.flush()

        # Re-insert node rows and capture a client-side id mapping for edges.
        node_pk: dict[str, uuid.UUID] = {}
        for n in topo.nodes:
            dev_id = uuid.UUID(n.device_id) if n.device_id else None
            row = TopologyNode(
                device_id=dev_id,
                node_type=NodeType(n.node_type.value),
                label=n.label,
            )
            db.add(row)
            db.flush()
            node_pk[n.id] = row.id
        for e in topo.edges:
            src = node_pk.get(e.source)
            tgt = node_pk.get(e.target)
            if src and tgt:
                db.add(TopologyEdge(source_id=src, target_id=tgt))
        db.flush()

    def _mark_failed(self, scan_id: uuid.UUID, error: str) -> None:
        db: Session = SessionLocal()
        try:
            scan = db.get(Scan, scan_id)
            if scan:
                scan.status = ScanStatus.FAILED
                scan.error = error
                scan.finished_at = datetime.now(timezone.utc)
                db.commit()
        finally:
            db.close()


# Module-level singleton used by the API layer.
scan_service = ScanService()
