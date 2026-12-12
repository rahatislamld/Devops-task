"""Entry point: `python -m app` serves, `python -m app healthcheck` probes."""

import logging
import signal
import sys
import urllib.request

import uvicorn

from app.config import Config, load_config
from app.logs import setup_logging
from app.main import create_app


def healthcheck(port: int) -> int:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as res:
            return 0 if res.status == 200 else 1
    except OSError:
        return 1


def serve(cfg: Config) -> None:
    setup_logging(cfg)
    # Uvicorn drains requests on SIGTERM, then re-raises the signal. This no-op
    # handler receives it, so a clean shutdown exits with code 0.
    signal.signal(signal.SIGTERM, lambda *_: None)
    uvicorn.run(
        create_app(cfg),
        host="0.0.0.0",  # noqa: S104 - must listen on all interfaces in a container
        port=cfg.port,
        log_config=None,  # keep our JSON formatter
        access_log=False,  # the middleware logs requests
        server_header=False,
        timeout_graceful_shutdown=cfg.shutdown_timeout,
    )
    logging.getLogger("app").info("server stopped")


if __name__ == "__main__":
    config = load_config()
    if sys.argv[1:] == ["healthcheck"]:
        sys.exit(healthcheck(config.port))
    serve(config)
