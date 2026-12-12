"""JSON logging to stdout using only the standard library."""

import json
import logging
import sys
from datetime import UTC, datetime

from app.config import Config

EXTRA_FIELDS = ("method", "path", "status", "duration_ms")


class JsonFormatter(logging.Formatter):
    def __init__(self, cfg: Config) -> None:
        super().__init__()
        self.base = {"env": cfg.env, "version": cfg.version}

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            **self.base,
        }
        entry.update({k: getattr(record, k) for k in EXTRA_FIELDS if hasattr(record, k)})
        if record.exc_info:
            # Kept inside one JSON line so a log shipper does not split it.
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def setup_logging(cfg: Config) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(cfg))
    logging.basicConfig(level=cfg.log_level, handlers=[handler], force=True)
