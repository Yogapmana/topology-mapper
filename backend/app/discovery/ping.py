"""ICMP ping sweep using system ping command (subprocess).

More reliable inside containers than Scapy's raw ICMP.
"""
from __future__ import annotations

import logging
import subprocess

from app.discovery.subnet import LocalNetwork

log = logging.getLogger(__name__)


def ping_sweep(network: LocalNetwork, timeout: float = 3.0) -> set[str]:
    """Ping a subnet via fping (preferred) or sequential system ping."""
    alive: set[str] = set()

    try:
        alive = _fping_sweep(network, timeout)
    except FileNotFoundError:
        alive = _sequential_ping(network, timeout)

    log.info("Ping sweep found %d hosts", len(alive))
    return alive


def _fping_sweep(network: LocalNetwork, timeout: float) -> set[str]:
    import ipaddress

    net = ipaddress.ip_network(network.cidr, strict=False)
    host_count = net.num_addresses - (2 if net.prefixlen < 31 else 0)
    per_host_ms = 500
    subprocess_timeout = max(timeout, host_count * 0.050 + 10.0)

    result = subprocess.run(
        [
            "fping", "-a", "-g", network.cidr,
            "-q", "-t", str(per_host_ms), "-r", "1",
        ],
        capture_output=True,
        text=True,
        timeout=subprocess_timeout,
    )
    alive: set[str] = set()
    for line in result.stdout.strip().splitlines():
        line = line.strip()
        if line:
            alive.add(line)
    return alive


def _sequential_ping(network: LocalNetwork, timeout: float) -> set[str]:
    alive: set[str] = set()
    from ipaddress import ip_network

    for host in ip_network(network.cidr).hosts():
        ip = str(host)
        try:
            result = subprocess.run(
                ["ping", "-c", "1", "-W", str(int(timeout)), ip],
                capture_output=True,
                timeout=timeout + 1,
            )
            if result.returncode == 0:
                alive.add(ip)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            continue
    return alive


def ping_host(ip: str, timeout: float = 1.0) -> bool:
    """Single-host liveness check via system ping."""
    try:
        result = subprocess.run(
            ["ping", "-c", "1", "-W", str(int(timeout)), ip],
            capture_output=True,
            timeout=timeout + 1,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
