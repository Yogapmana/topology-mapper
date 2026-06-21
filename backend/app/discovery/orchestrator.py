"""Discovery orchestrator — runs discovery + enrichment and yields raw host facts.

This is the Phase 1+2 pipeline. It is a *pure function* over the network: it
does not touch the database. scan_service.py persists results and emits events.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

from app.config import settings
from app.classification.classifier import DeviceEvidence, classify
from app.classification.hostname import resolve_hostname
from app.classification.os_fingerprint import normalize_os, os_guess
from app.classification.ports import scan_ports
from app.classification.vendor import lookup_vendor
from app.discovery.arp_scan import arp_scan
from app.discovery.ping import ping_sweep
from app.discovery.subnet import LocalNetwork, detect_local_network, is_gateway_ip
from app.snmp.client import query_device

log = logging.getLogger(__name__)


@dataclass
class HostFact:
    ip: str
    mac: str | None = None
    vendor: str | None = None
    hostname: str | None = None
    os: str | None = None
    open_ports: list[int] = field(default_factory=list)
    is_gateway: bool = False
    snmp_available: bool = False
    bridge_macs: list[str] = field(default_factory=list)
    device_type: str = "unknown"
    confidence: float = 0.0


def detect_network(subnet: str | None = None) -> LocalNetwork:
    """Resolve the network to scan (override-aware)."""
    if subnet:
        # Build a minimal LocalNetwork from an explicit CIDR.
        return _network_from_cidr(subnet)
    return detect_local_network()


def _network_from_cidr(cidr: str) -> LocalNetwork:
    gw_ip, iface = None, settings.scan_interface
    try:
        gw_ip, iface = _quick_default_route()
    except Exception:  # pragma: no cover
        pass
    return LocalNetwork(
        interface=iface or "override",
        ip="0.0.0.0",
        mac=None,
        gateway=gw_ip,
        cidr=cidr,
    )


def _quick_default_route() -> tuple[str | None, str | None]:
    import netifaces

    default = netifaces.gateways().get("default", {}).get(netifaces.AF_INET)
    if default:
        return default[0], default[1]
    return None, None


def discover(network: LocalNetwork, deep: bool = True) -> list[HostFact]:
    """Run the full discovery + enrichment pipeline against ``network``.

    ``deep`` enables OS fingerprinting and SNMP (slower per host).
    """
    log.info("Discovery starting on %s (deep=%s)", network.cidr, deep)

    # --- Phase 1: liveness discovery (ARP primary, ping secondary) ---
    try:
        arp_results = arp_scan(network, timeout=settings.scan_timeout)
    except PermissionError:
        log.warning("ARP scan requires root/CAP_NET_RAW, falling back to ping-only")
        arp_results = []
    by_ip: dict[str, str | None] = {r.ip: r.mac for r in arp_results}

    try:
        ping_ips = ping_sweep(network, timeout=settings.scan_timeout)
    except PermissionError:
        log.warning("Ping sweep requires root/CAP_NET_RAW")
        ping_ips = set()
    for ip in ping_ips:
        by_ip.setdefault(ip, None)

    # --- Phase 1b: try to fill missing MACs from the kernel ARP cache ---
    macs_needed = [ip for ip, mac in by_ip.items() if mac is None]
    if macs_needed:
        from app.discovery.arp_scan import _read_system_arp_cache
        cache_entries = _read_system_arp_cache(network.cidr)
        cache_by_ip = {e.ip: e.mac for e in cache_entries}
        for ip in macs_needed:
            cached_mac = cache_by_ip.get(ip)
            if cached_mac:
                by_ip[ip] = cached_mac

    if not by_ip:
        log.warning("No hosts discovered on %s", network.cidr)
        return []

    # --- Phase 2: per-host enrichment ---
    facts: list[HostFact] = []
    with ThreadPoolExecutor(max_workers=settings.enrichment_workers) as pool:
        futures = {
            pool.submit(_enrich, ip, mac, network, deep): ip
            for ip, mac in by_ip.items()
        }
        for fut in as_completed(futures):
            ip = futures[fut]
            try:
                facts.append(fut.result())
            except Exception as exc:  # pragma: no cover
                log.warning("Enrichment failed for %s: %s", ip, exc)

    log.info("Discovery finished: %d hosts enriched", len(facts))
    return facts


def _enrich(ip: str, mac: str | None, network: LocalNetwork, deep: bool) -> HostFact:
    """Gather all per-host signals and classify."""
    is_gateway = is_gateway_ip(ip, network)

    vendor = lookup_vendor(mac) if mac else None
    hostname = resolve_hostname(ip, timeout=settings.scan_timeout)
    ports_info = scan_ports(ip)
    open_ports = sorted(ports_info.get("open", []))

    os_raw = None
    snmp_available = False
    bridge_macs: list[str] = []
    if deep:
        os_raw = os_guess(ip)
        snmp = query_device(ip)
        snmp_available = snmp.available
        bridge_macs = snmp.bridge_macs
        # SNMP sysDescr sometimes reveals the OS family for switches/routers.
        if not os_raw:
            os_raw = None

    evidence = DeviceEvidence(
        ip=ip,
        mac=mac,
        vendor=vendor,
        hostname=hostname,
        os=normalize_os(os_raw),
        open_ports=open_ports,
        is_gateway=is_gateway,
        snmp_available=snmp_available,
        bridge_macs=bridge_macs,
    )
    classification = classify(evidence)

    return HostFact(
        ip=ip,
        mac=mac,
        vendor=vendor,
        hostname=hostname,
        os=evidence.os,
        open_ports=open_ports,
        is_gateway=is_gateway,
        snmp_available=snmp_available,
        bridge_macs=bridge_macs,
        device_type=classification.device_type.value,
        confidence=classification.confidence,
    )
