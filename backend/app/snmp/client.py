"""SNMP v1/v2c queries via snmpget / snmpwalk subprocess.

Used to identify managed switches/routers and read the bridge MIB for L2
topology. Relies on net-snmp-utils being installed in the container.
"""
from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass, field
from typing import IO

from app.config import settings

log = logging.getLogger(__name__)


@dataclass
class SnmpInfo:
    available: bool = False
    sys_name: str | None = None
    sys_descr: str | None = None
    bridge_macs: list[str] = field(default_factory=list)


def _run_snmp_cmd(cmd: list[str], timeout: int = 5) -> str | None:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            return None
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
        log.debug("SNMP command failed: %s", exc)
        return None


def _parse_snmp_output(output: str) -> str | None:
    for line in output.splitlines():
        if "=" in line:
            val = line.split("=", 1)[1].strip()
            return val
    return None


def _get(ip: str, oids: list[str], community: str | None = None) -> dict[str, str]:
    community = community or settings.snmp_community
    out: dict[str, str] = {}

    for oid in oids:
        cmd = [
            "snmpget",
            "-v", "2c",
            "-c", community,
            "-O", "qv",  # quick, value only
            "-t", str(int(settings.snmp_timeout)),
            f"{ip}:161",
            oid,
        ]
        output = _run_snmp_cmd(cmd, timeout=settings.snmp_timeout + 2)
        if output:
            out[oid] = output

    return out


def _walk(
    ip: str, root_oid: str, community: str | None = None, limit: int = 256
) -> list[tuple[str, str]]:
    community = community or settings.snmp_community
    out: list[tuple[str, str]] = []

    cmd = [
        "snmpwalk",
        "-v", "2c",
        "-c", community,
        "-O", "qv",  # quick, value only
        "-t", str(int(settings.snmp_timeout)),
        f"{ip}:161",
        root_oid,
    ]
    output = _run_snmp_cmd(cmd, timeout=settings.snmp_timeout + 2)
    if not output:
        return out

    for line in output.splitlines():
        if len(out) >= limit:
            break
        out.append((root_oid, line))

    return out


def query_device(ip: str, community: str | None = None) -> SnmpInfo:
    info = SnmpInfo()

    scalars = _get(
        ip,
        ["1.3.6.1.2.1.1.5.0", "1.3.6.1.2.1.1.1.0"],
        community=community,
    )
    for oid, val in scalars.items():
        if oid.startswith("1.3.6.1.2.1.1.5"):
            info.sys_name = val
            info.available = True
        elif oid.startswith("1.3.6.1.2.1.1.1"):
            info.sys_descr = val
            info.available = True

    bridge_rows = _walk(ip, "1.3.6.1.2.1.17.4.3.1.1", community=community)
    if bridge_rows:
        info.available = True
        for _oid, val in bridge_rows:
            mac = _octets_to_mac(val)
            if mac:
                info.bridge_macs.append(mac)

    return info


def _octets_to_mac(val: str) -> str | None:
    try:
        parts = val.replace("0x", "").split()
        if len(parts) == 6:
            return ":".join(p.upper().zfill(2) for p in parts)
        cleaned = val.replace("0x", "").replace(" ", "").replace(":", "")
        if len(cleaned) == 12:
            return ":".join(cleaned[i : i + 2].upper() for i in range(0, 12, 2))
    except Exception:
        return None
    return None
