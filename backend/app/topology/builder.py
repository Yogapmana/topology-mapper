"""Topology builder — converts classified devices into a nodes/edges graph.

Level 1: every device connects to the gateway (star topology).
Level 2: switches discovered via SNMP (bridge MIB) re-parent the MACs they
report, so their downstream devices hang off the switch instead of the gateway.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.models import DeviceType, NodeType
from app.schemas import (
    Topology,
    TopologyEdgeOut,
    TopologyNodeOut,
)


@dataclass
class _SwitchInfo:
    """Switch MAC -> set of downstream device MACs (from bridge MIB)."""
    downstream_macs: set[str] = field(default_factory=set)


def build_topology(
    devices: list,
    *,
    gateway_ip: str | None = None,
    internet_node: bool = True,
) -> Topology:
    """Build a Topology graph from a list of Device ORM rows.

    ``devices`` items must expose: id, ip_address, mac_address, hostname,
    device_type, is_gateway, and (optionally) extra.switch_macs / extra.bridge_macs.
    """
    now = datetime.now(timezone.utc)
    nodes: list[TopologyNodeOut] = []
    edges: list[TopologyEdgeOut] = []

    def _dev_label(d) -> str:
        return d.hostname or d.ip_address

    # --- Optional upstream nodes ---
    internet_id = "internet"
    if internet_node:
        nodes.append(
            TopologyNodeOut(
                id=internet_id,
                node_type=NodeType.INTERNET,
                label="Internet",
                data={"kind": "internet"},
            )
        )

    # --- Find or synthesize a gateway node ---
    gateway = next((d for d in devices if getattr(d, "is_gateway", False)), None)
    if gateway is None and gateway_ip:
        gateway = next((d for d in devices if d.ip_address == gateway_ip), None)

    gateway_node_id = f"gw-{gateway.id}" if gateway else "gw-default"
    if gateway is not None:
        nodes.append(
            TopologyNodeOut(
                id=gateway_node_id,
                device_id=str(gateway.id),
                node_type=NodeType.GATEWAY,
                label=_dev_label(gateway),
                data={"ip": gateway.ip_address, "mac": gateway.mac_address, "kind": "gateway"},
            )
        )
        if internet_node:
            edges.append(_edge(internet_id, gateway_node_id, kind="uplink"))
    else:
        # No gateway discovered — create a synthetic one so the graph still has a root.
        nodes.append(
            TopologyNodeOut(
                id=gateway_node_id,
                node_type=NodeType.GATEWAY,
                label="Gateway",
                data={"kind": "gateway", "synthetic": True},
            )
        )
        if internet_node:
            edges.append(_edge(internet_id, gateway_node_id, kind="uplink"))

    # --- Map switches (SNMP bridge MIB) for Level 2 parenting ---
    switches: dict[str, _SwitchInfo] = {}
    switch_device_by_mac: dict[str, object] = {}
    for d in devices:
        if d.device_type != DeviceType.SWITCH:
            continue
        mac = (d.mac_address or "").upper()
        extra = getattr(d, "extra", None) or {}
        bridge_macs = {m.upper() for m in extra.get("bridge_macs", [])}
        switches[mac] = _SwitchInfo(downstream_macs=bridge_macs)
        switch_device_by_mac[mac] = d

    # --- Add every non-gateway device as a node ---
    switch_node_ids: dict[str, str] = {}  # mac -> node id, for switches
    for d in devices:
        if getattr(d, "is_gateway", False) and d is gateway:
            continue
        node_id = f"dev-{d.id}"
        mac = (d.mac_address or "").upper()
        data = {
            "ip": d.ip_address,
            "mac": d.mac_address,
            "vendor": d.vendor,
            "os": d.os,
            "device_type": d.device_type.value if hasattr(d.device_type, "value") else d.device_type,
            "confidence": float(getattr(d, "confidence", 0.0)),
            "hostname": d.hostname,
            "kind": "device",
        }
        nodes.append(
            TopologyNodeOut(
                id=node_id,
                device_id=str(d.id),
                node_type=NodeType.SWITCH if d.device_type == DeviceType.SWITCH else NodeType.DEVICE,
                label=_dev_label(d),
                data=data,
            )
        )
        if mac in switch_device_by_mac:
            switch_node_ids[mac] = node_id

    # --- Edges: parent each device under gateway, or under a switch if it learned it ---
    for d in devices:
        if getattr(d, "is_gateway", False) and d is gateway:
            continue
        node_id = f"dev-{d.id}"
        mac = (d.mac_address or "").upper()
        parent_id = gateway_node_id
        # Did any switch report this MAC in its bridge table?
        for sw_mac, info in switches.items():
            if mac and mac in info.downstream_macs and sw_mac in switch_node_ids:
                parent_id = switch_node_ids[sw_mac]
                break
        edges.append(_edge(parent_id, node_id, kind="link"))

    return Topology(nodes=nodes, edges=edges, generated_at=now)


def _edge(source: str, target: str, *, kind: str = "link") -> TopologyEdgeOut:
    return TopologyEdgeOut(
        id=f"e-{uuid.uuid5(uuid.NAMESPACE_URL, f'{source}->{target}')}",
        source=source,
        target=target,
        data={"kind": kind},
    )
