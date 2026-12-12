"""Configuration, read only from environment variables."""

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    port: int = 8080
    env: str = "development"
    log_level: str = "INFO"
    version: str = "dev"
    shutdown_timeout: int = 8
    debug_endpoints: bool = False


def load_config(environ: Mapping[str, str] = os.environ) -> Config:
    """Build the config, failing fast on invalid values."""
    port = int(environ.get("PORT") or 8080)
    if not 1 <= port <= 65535:
        raise ValueError(f"invalid PORT {port}")
    level = (environ.get("LOG_LEVEL") or "INFO").upper()
    if level not in logging.getLevelNamesMapping():
        raise ValueError(f"invalid LOG_LEVEL {level}")
    return Config(
        port=port,
        env=environ.get("APP_ENV") or "development",
        log_level=level,
        version=environ.get("APP_VERSION") or "dev",
        shutdown_timeout=int(environ.get("SHUTDOWN_TIMEOUT") or 8),
        debug_endpoints=(environ.get("ENABLE_DEBUG_ENDPOINTS") or "").lower() == "true",
    )
