"""Device classifier — applies weighted heuristic rules to determine device_type.

Rules are derived from Implementation-Plan.md (Phase 2). Each rule contributes
a weighted vote; the highest-scoring type wins, and the normalized score becomes
the confidence (0-100).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.models import DeviceType

# Vendor substrings → likely type. Matched case-insensitively against the OUI vendor.
ROUTER_VENDORS = {
    "mikrotik", "cisco", "ubiquiti", "tp-link", "tp link", "tenda",
    "asus", "netgear", "huawei", "zte", "d-link", "dlink", "linksys",
    "belkin", "zyxel", "juniper", "aruba", "mikrotik", " RouterOS",
}
SWITCH_VENDORS = {"cisco", "huawei", "hpe", "arista", "dell", "tp-link", "netgear", "zyxel"}
MOBILE_VENDORS = {"samsung", "xiaomi", "oppo", "oneplus", "huawei", "motorola", "lg", "google"}
PRINTER_VENDORS = {"hp", "hewlett", "epson", "canon", "brother", "lexmark", "xerox", "ricoh"}
IOT_VENDORS = {"espressif", "tuya", "tplink", "shelly", "sonoff", "raspberry"}

# Ports that strongly hint at a device class.
PRINTER_PORTS = {9100, 515, 631}     # raw, lpd, ipp
SWITCH_PORTS = {161}                 # SNMP
SERVER_PORTS = {22, 80, 443, 3389, 8080, 8443, 21, 25, 3306, 5432, 6379}
IOT_PORTS = {1883, 8883}             # MQTT


@dataclass
class Classification:
    device_type: DeviceType = DeviceType.UNKNOWN
    confidence: float = 0.0
    votes: dict[str, float] = field(default_factory=dict)


@dataclass
class DeviceEvidence:
    """Inputs gathered about a host, fed to the classifier."""
    ip: str
    mac: str | None = None
    vendor: str | None = None
    hostname: str | None = None
    os: str | None = None
    open_ports: list[int] = field(default_factory=list)
    is_gateway: bool = False
    snmp_available: bool = False
    bridge_macs: list[str] = field(default_factory=list)


def classify(ev: DeviceEvidence) -> Classification:
    """Return the best-guess device_type + confidence from gathered evidence."""
    votes: dict[str, float] = {t.value: 0.0 for t in DeviceType}
    vendor_l = (ev.vendor or "").lower()
    os_l = (ev.os or "").lower()
    host_l = (ev.hostname or "").lower()
    ports = set(ev.open_ports or [])
    learned = (ev.bridge_macs or [])

    # --- Router ---
    if ev.is_gateway:
        votes[DeviceType.ROUTER.value] += 3.0
    if any(v in vendor_l for v in ROUTER_VENDORS):
        votes[DeviceType.ROUTER.value] += 1.5
    if "router" in host_l or "router" in vendor_l:
        votes[DeviceType.ROUTER.value] += 1.0

    # --- Switch ---
    if ev.snmp_available and learned:
        votes[DeviceType.SWITCH.value] += 3.0
    elif ev.snmp_available:
        votes[DeviceType.SWITCH.value] += 1.0
    if any(v in vendor_l for v in SWITCH_VENDORS) and not ev.is_gateway:
        votes[DeviceType.SWITCH.value] += 0.75
    if "switch" in host_l or "switch" in vendor_l:
        votes[DeviceType.SWITCH.value] += 1.0

    # --- Printer ---
    if ports & PRINTER_PORTS:
        votes[DeviceType.PRINTER.value] += 3.0
    if any(v in vendor_l for v in PRINTER_VENDORS):
        votes[DeviceType.PRINTER.value] += 1.0
    if "printer" in host_l or "hp-" in host_l or "canon" in host_l:
        votes[DeviceType.PRINTER.value] += 1.0

    # --- Smartphone / Laptop / PC by OS ---
    if "android" in os_l:
        votes[DeviceType.SMARTPHONE.value] += 3.0
    if "ios" in os_l or "iphone" in os_l:
        votes[DeviceType.SMARTPHONE.value] += 3.0
    if any(v in vendor_l for v in MOBILE_VENDORS) and not ports:
        votes[DeviceType.SMARTPHONE.value] += 1.0
    if "apple" in vendor_l:
        # Could be Mac or iPhone; OS fingerprint disambiguates, but lean laptop/pc.
        votes[DeviceType.LAPTOP.value] += 0.5
    if "windows" in os_l:
        votes[DeviceType.PC.value] += 1.0
        votes[DeviceType.LAPTOP.value] += 0.5
    if "macos" in os_l or "mac os" in os_l:
        votes[DeviceType.LAPTOP.value] += 2.5
    if "linux" in os_l:
        # Linux on the wire could be PC, server, or IoT; let ports decide further.
        votes[DeviceType.PC.value] += 0.5

    # --- Server ---
    server_hits = ports & SERVER_PORTS
    if len(server_hits) >= 2:
        votes[DeviceType.SERVER.value] += 2.5
    elif server_hits:
        votes[DeviceType.SERVER.value] += 1.0
    if any(k in host_l for k in ("server", "nas", "srv", "db", "web")):
        votes[DeviceType.SERVER.value] += 1.0

    # --- IoT ---
    if ports & IOT_PORTS or any(v in vendor_l for v in IOT_VENDORS):
        votes[DeviceType.IOT.value] += 2.0

    # --- Determine winner ---
    best_type, best_score = max(votes.items(), key=lambda kv: kv[1])
    total = sum(votes.values())
    if best_score <= 0:
        return Classification(device_type=DeviceType.UNKNOWN, confidence=0.0, votes=votes)

    # Confidence: share of total votes, scaled to 0-100, floored for strong signals.
    confidence = round(min(100.0, (best_score / total) * 100) if total else 0.0, 1)
    # Strongest evidence (gateway, bridge MIB, printer port) should read high confidence.
    if best_score >= 3.0:
        confidence = max(confidence, 85.0)

    return Classification(
        device_type=DeviceType(best_type), confidence=confidence, votes=votes
    )
