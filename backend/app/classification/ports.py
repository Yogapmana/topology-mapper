"""TCP port scanning via python-nmap (uses the nmap binary)."""
from __future__ import annotations

import logging

import nmap

log = logging.getLogger(__name__)

# Common service ports we care about for classification.
WELL_KNOWN_PORTS = "21,22,23,25,53,80,110,135,139,143,443,445,515,631,9100,3389,5900,8080,8443"


def scan_ports(ip: str, ports: str = WELL_KNOWN_PORTS, timeout_args: str = "-T4") -> dict:
    """Run a fast TCP connect scan against an IP.

    Returns ``{"open": [..], "filtered": [..], "os_guess": str | None}``.
    """
    result: dict = {"open": [], "filtered": [], "os_guess": None}
    try:
        nm = nmap.PortScanner()
        nm.scan(hosts=ip, ports=ports, arguments=f"{timeout_args} -sT -Pn")
        if ip in nm.all_hosts():
            for proto in nm[ip].all_protocols():
                for port, state in nm[ip][proto].items():
                    label = state.get("state")
                    if label == "open":
                        result["open"].append(int(port))
                    elif label == "filtered":
                        result["filtered"].append(int(port))
    except nmap.PortScannerError as exc:
        log.debug("nmap scan error for %s: %s", ip, exc)
    except Exception as exc:  # pragma: no cover
        log.warning("Port scan failed for %s: %s", ip, exc)
    return result
