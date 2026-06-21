"""MAC OUI vendor lookup using the IEEE OUI database.

Downloads and caches the IEEE OUI list on first access.
Avoids the asyncio conflicts that ``mac-vendor-lookup`` triggers inside uvicorn.
"""
from __future__ import annotations

import logging
import os
import re
import urllib.request

log = logging.getLogger(__name__)

# IEEE OUI database (redirects to /oui/oui.txt automatically).
_OUI_URL = "http://standards-oui.ieee.org/oui.txt"
# We reuse the same cache path as the mac-vendor-lookup library.
_CACHE_PATH = os.path.join(os.path.expanduser("~"), ".cache", "mac-vendors.txt")

_prefixes: dict[str, str] | None = None


def _load_oui() -> dict[str, str]:
    cache = _CACHE_PATH

    if not os.path.isfile(cache) or os.path.getsize(cache) == 0:
        _download_oui(cache)

    prefixes: dict[str, str] = {}
    try:
        with open(cache) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                # IEEE OUI format: "XXXXXX  (base 16)  Vendor Name"
                m = re.match(r"^([0-9A-Fa-f]{6})\s+\(base\s+16\)\s+(.+)$", line)
                if m:
                    prefixes[m.group(1).upper()] = m.group(2).strip()
    except OSError as exc:
        log.warning("Could not read OUI cache %s: %s", cache, exc)

    log.info("Loaded %d OUI prefixes", len(prefixes))
    return prefixes


def _download_oui(path: str) -> None:
    """Download the raw IEEE OUI file and save it (to be parsed on load)."""
    try:
        log.info("Downloading OUI vendor list from %s", _OUI_URL)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(
            _OUI_URL,
            headers={"User-Agent": "NetworkTopologyMapper/1.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        with open(path, "wb") as f:
            f.write(data)
        log.info("OUI vendor list saved to %s (%d bytes)", path, len(data))
    except Exception as exc:
        log.warning("Could not download OUI list: %s", exc)


def _get_prefixes() -> dict[str, str]:
    global _prefixes
    if _prefixes is None:
        _prefixes = _load_oui()
    return _prefixes


def lookup_vendor(mac: str | None) -> str | None:
    """Return the vendor (OUI) name for a MAC address, or None."""
    if not mac:
        return None
    mac = mac.replace("-", ":").upper()
    try:
        prefix = mac.replace(":", "")[:6]
        return _get_prefixes().get(prefix)
    except Exception:
        return None
