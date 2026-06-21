"""ARP scan using Scapy, with system ARP cache fallback.

Sends ARP who-has requests for every host in the CIDR and collects the
IP+MAC pairs from the replies. Requires root / CAP_NET_RAW.

If Scapy is unavailable or returns no results, falls back to parsing the
kernel ARP table (/proc/net/arp) so that MACs are still discovered for hosts
the system has recently communicated with.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from scapy.arch import get_if_hwaddr
from scapy.config import conf
from scapy.interfaces import get_working_ifaces
from scapy.layers.l2 import ARP, Ether
from scapy.sendrecv import srp

from app.discovery.subnet import LocalNetwork

log = logging.getLogger(__name__)


@dataclass
class ArpResult:
    ip: str
    mac: str


def _resolve_iface(name: str | None) -> str | None:
    """Resolve an interface name Scapy understands."""
    if name:
        return name
    try:
        for iface in get_working_ifaces():
            return iface.name
    except Exception:  # pragma: no cover - environment-dependent
        return conf.iface if isinstance(conf.iface, str) else None
    return None


ARP_CACHE_PATH = "/proc/net/arp"


def _read_system_arp_cache(cidr: str | None = None) -> list[ArpResult]:
    """Parse the kernel ARP table and return complete (IP, MAC) entries.

    Optionally filters to hosts inside *cidr* (string ``"10.0.0.0/24"``).
    This works without any special privileges since the kernel maintains the
    ARP table from regular traffic.
    """
    import ipaddress

    net = ipaddress.ip_network(cidr) if cidr else None
    results: list[ArpResult] = []

    try:
        with open(ARP_CACHE_PATH) as f:
            next(f, None)  # skip header
            for line in f:
                parts = line.split()
                if len(parts) < 6:
                    continue
                ip_str, _hw_type, flags, hw_addr, _mask, _device = parts[:6]
                # 0x2 = complete (resolved) entry
                if int(flags, 16) & 0x2:
                    mac = hw_addr.upper()
                    if mac == "00:00:00:00:00:00" or "?" in mac:
                        continue
                    if net and ipaddress.ip_address(ip_str) not in net:
                        continue
                    results.append(ArpResult(ip=ip_str, mac=mac))
    except (FileNotFoundError, PermissionError, OSError) as exc:
        log.warning("Could not read %s: %s", ARP_CACHE_PATH, exc)

    log.info("System ARP cache returned %d entries", len(results))
    return results


def arp_scan(network: LocalNetwork, timeout: float = 3.0, iface: str | None = None) -> list[ArpResult]:
    """Perform an ARP sweep across the subnet and return responders.

    Falls back to the kernel ARP table when the Scapy broadcast scan fails
    or returns no results.
    """
    iface_name = _resolve_iface(iface or network.interface)
    log.info("ARP scan on %s (%s), iface=%s", network.cidr, network.ip, iface_name)

    results: list[ArpResult] = []
    try:
        if iface_name:
            conf.iface = iface_name
        ether = Ether(dst="ff:ff:ff:ff:ff:ff")
        arp = ARP(pdst=network.cidr)
        ans, _unans = srp(ether / arp, timeout=timeout, verbose=0, retry=1)

        for _sent, received in ans:
            mac = received.hwsrc.upper()
            ip = received.psrc
            results.append(ArpResult(ip=ip, mac=mac))
    except PermissionError:  # pragma: no cover - needs root
        log.warning("ARP scan requires root/CAP_NET_RAW, falling back to system ARP cache")
        return _read_system_arp_cache(network.cidr)
    except Exception as exc:  # pragma: no cover
        log.warning("ARP scan failed: %s, falling back to system ARP cache", exc)
        return _read_system_arp_cache(network.cidr)

    if not results:
        log.info("ARP scan found no hosts, trying system ARP cache as fallback")
        results = _read_system_arp_cache(network.cidr)
    else:
        log.info("ARP scan found %d hosts", len(results))

    return results


def local_mac(iface: str | None = None) -> str | None:
    """Return the MAC address of the local interface (best-effort)."""
    try:
        return get_if_hwaddr(_resolve_iface(iface)).upper()
    except Exception:  # pragma: no cover
        return None
