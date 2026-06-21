"""Hostname resolution via reverse DNS / NetBIOS fallback."""
from __future__ import annotations

import logging
import socket

log = logging.getLogger(__name__)


def resolve_hostname(ip: str, timeout: float = 1.0) -> str | None:
    """Best-effort hostname lookup for an IP."""
    socket.setdefaulttimeout(timeout)
    try:
        host, _aliases, _addr = socket.gethostbyaddr(ip)
        if host:
            # Strip DNS suffix for readability; keep FQDN if short.
            return host.split(".")[0] if "." in host and not host[0].isdigit() else host
    except (socket.herror, socket.gaierror, socket.timeout):
        pass
    finally:
        socket.setdefaulttimeout(None)
    return None
