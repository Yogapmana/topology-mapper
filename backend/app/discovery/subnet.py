"""Local subnet and gateway detection.

Uses the routing table / default interface to find the network CIDR we should
scan. Falls back gracefully when running in restricted environments.
"""
from __future__ import annotations

import socket
import struct
from dataclasses import dataclass

import netaddr
import netifaces

from app.config import settings


@dataclass(frozen=True)
class LocalNetwork:
    interface: str
    ip: str
    mac: str | None
    gateway: str | None
    cidr: str  # e.g. 192.168.1.0/24

    @property
    def broadcast(self) -> str:
        return str(netaddr.IPNetwork(self.cidr).broadcast)

    def hosts(self) -> list[str]:
        # Skip network + broadcast for /24-and-smaller; for /31-/32 return as-is.
        net = netaddr.IPNetwork(self.cidr)
        if net.prefixlen >= 31:
            return [str(ip) for ip in net]
        return [str(ip) for ip in net.iter_hosts()]


def _default_gateway() -> tuple[str | None, str | None]:
    """Return (gateway_ip, interface) from the default route, or (None, None)."""
    gws = netifaces.gateways()
    default = gws.get("default", {})
    inet = default.get(netifaces.AF_INET)
    if inet:
        gw_ip, iface = inet
        return gw_ip, iface
    # No default route — pick first non-loopback gateway entry if any.
    for entry in gws.get(netifaces.AF_INET, []):
        if entry and entry[1] not in ("lo",):
            return entry[0], entry[1]
    return None, None


def detect_local_network() -> LocalNetwork:
    """Detect the local network for scanning."""
    if settings.scan_subnet_override:
        # Override provided: still try to read the local IP/mac/gateway.
        gw_ip, iface = _default_gateway()
        ip, mac = _iface_addrs(iface) if iface else (None, None)
        return LocalNetwork(
            interface=iface or settings.scan_interface or "override",
            ip=ip or "0.0.0.0",
            mac=mac,
            gateway=gw_ip,
            cidr=settings.scan_subnet_override,
        )

    gw_ip, iface = _default_gateway()
    if not iface:
        iface = settings.scan_interface
    if not iface:
        # Last resort: the interface of the socket we'd use to reach the internet.
        iface = _iface_for_external_route()
    if not iface:
        raise RuntimeError(
            "Could not detect a default network interface. "
            "Set SCAN_INTERFACE or SCAN_SUBNET_OVERRIDE in the environment."
        )

    ip, mac = _iface_addrs(iface)
    if not ip:
        raise RuntimeError(f"Interface {iface} has no IPv4 address.")

    cidr = _cidr_for(iface, ip)
    return LocalNetwork(interface=iface, ip=ip, mac=mac, gateway=gw_ip, cidr=cidr)


def _iface_addrs(iface: str | None) -> tuple[str | None, str | None]:
    if not iface or iface not in netifaces.interfaces():
        return None, None
    addrs = netifaces.ifaddresses(iface)
    inet = addrs.get(netifaces.AF_INET, [{}])
    ip = inet[0].get("addr") if inet else None
    link = addrs.get(netifaces.AF_LINK, [{}])
    mac = link[0].get("addr") if link else None
    return ip, mac.upper() if mac else None


def _cidr_for(iface: str, ip: str) -> str:
    """Compute the CIDR for an interface from its netmask."""
    try:
        addrs = netifaces.ifaddresses(iface)
        inet = addrs.get(netifaces.AF_INET, [{}])[0]
        mask = inet.get("netmask")
        if mask:
            network = netaddr.IPNetwork(f"{ip}/{mask}")
            return str(network.cidr)
    except (IndexError, ValueError, KeyError):
        pass
    # Fallback: assume /24 (common for small LANs).
    return f"{ip}/24"


def _iface_for_external_route() -> str | None:
    """Find the interface used to reach a public IP (8.8.8.8) without sending data."""
    try:
        # Connect to a remote UDP socket; this selects the route but sends nothing.
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 53))
            local_ip = s.getsockname()[0]
        finally:
            s.close()
    except OSError:
        return None

    for iface in netifaces.interfaces():
        ip, _ = _iface_addrs(iface)
        if ip == local_ip:
            return iface
    return None


def is_gateway_ip(ip: str, network: LocalNetwork) -> bool:
    """Heuristic: a gateway is usually .1 within the subnet (or the detected gw)."""
    if network.gateway and ip == network.gateway:
        return True
    try:
        host = netaddr.IPAddress(ip)
        net = netaddr.IPNetwork(network.cidr)
        # Common gateway positions: first host, or x.x.x.1.
        return host in (net.ip + 1, list(net.iter_hosts())[0] if list(net.iter_hosts()) else net.ip + 1)
    except (ValueError, IndexError):
        return False


def cidr_to_range(cidr: str) -> tuple[int, int]:
    """Return (start, end) as packed ints for a CIDR — used by ARP sweep."""
    net = netaddr.IPNetwork(cidr)
    return int(net.network), int(net.broadcast)
