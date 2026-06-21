"""Application configuration loaded from environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Core ---
    app_name: str = "Network Topology Mapper"
    app_version: str = "1.0.0"
    debug: bool = False

    # --- Database ---
    database_url: str = "postgresql://ntm:ntm@localhost:5432/ntm"

    # --- CORS ---
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:8080"]

    # --- Scanning ---
    # Optional override: if set, the scanner uses this CIDR instead of auto-detecting.
    scan_subnet_override: str | None = None
    # Optional network interface to bind scanning to. None = auto-detect default route.
    scan_interface: str | None = None
    # Per-host timeout for slow operations (seconds).
    scan_timeout: float = 10.0
    # How long a device can be unseen before it's considered offline (seconds).
    offline_after_seconds: int = 600
    # Concurrency for per-device enrichment.
    enrichment_workers: int = 16

    # --- SNMP ---
    snmp_community: str = "public"
    snmp_timeout: float = 1.0
    snmp_retries: int = 1


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
