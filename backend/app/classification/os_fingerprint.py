"""OS fingerprinting via nmap -O (requires root), with TTL fallback."""
from __future__ import annotations

import logging

import nmap

log = logging.getLogger(__name__)


_TTL_OS_MAP: list[tuple[range, str]] = [
    (range(60, 70), "Linux"),
    (range(120, 130), "Windows"),
    (range(245, 260), "Network Device"),
]


def os_guess(ip: str) -> str | None:
    """Attempt OS detection. Returns the top OS guess or None.

    Tries nmap -O first; falls back to ICMP TTL heuristics.
    """
    result = _os_guess_nmap(ip)
    if result:
        return result
    result = _os_guess_ttl(ip)
    if result:
        log.debug("TTL-based OS guess for %s: %s", ip, result)
    return result


def _os_guess_nmap(ip: str) -> str | None:
    """OS detection via nmap -O (requires root / CAP_NET_RAW)."""
    try:
        nm = nmap.PortScanner()
        nm.scan(hosts=ip, arguments="-O --osscan-limit -T4")
        if ip in nm.all_hosts():
            matches = nm[ip].get("osmatch", [])
            if matches:
                top = matches[0]
                osname = top.get("name")
                return osname if osname else None
    except nmap.PortScannerError as exc:
        log.debug("nmap -O error for %s: %s", ip, exc)
    except Exception as exc:  # pragma: no cover
        log.warning("OS fingerprint failed for %s: %s", ip, exc)
    return None


def _os_guess_ttl(ip: str) -> str | None:
    """Heuristic OS detection from the TTL of an ICMP echo reply.

    Uses the system ``ping`` command so no special privileges are needed.
    """
    try:
        import subprocess
        import re

        result = subprocess.run(
            ["ping", "-c", "1", "-W", "2", ip],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            return None
        m = re.search(r"ttl=(\d+)", result.stdout, re.IGNORECASE)
        if not m:
            return None
        ttl = int(m.group(1))
        for rng, name in _TTL_OS_MAP:
            if ttl in rng:
                return name
        return f"TTL={ttl}"
    except FileNotFoundError:
        log.debug("ping command not found")
    except (subprocess.TimeoutExpired, OSError):
        pass
    except Exception:
        pass
    return None


def normalize_os(raw: str | None) -> str | None:
    """Collapse a verbose nmap OS guess into a family name."""
    if not raw:
        return None
    low = raw.lower()
    if "linux" in low:
        return "Linux"
    if "windows" in low or "microsoft" in low:
        return "Windows"
    if "mac os" in low or "apple" in low or "darwin" in low:
        return "macOS"
    if "android" in low:
        return "Android"
    if "ios" in low or "iphone" in low or "ipad" in low:
        return "iOS"
    if "freebsd" in low or "openbsd" in low:
        return "BSD"
    if low.startswith("ttl="):
        return raw
    return raw.split(" ")[0]
