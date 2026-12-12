"""The web application: routes and request instrumentation."""

import logging
import time

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    ProcessCollector,
    generate_latest,
)

from app.config import Config

log = logging.getLogger("app")
BUCKETS = (0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5)
METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}


def create_app(cfg: Config) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    registry = CollectorRegistry()
    ProcessCollector(registry=registry)
    requests = Counter(
        "http_requests_total", "Total HTTP requests.",
        ["method", "path", "status"], registry=registry,
    )
    errors = Counter(
        "http_request_errors_total", "HTTP requests that returned 5xx.",
        ["method", "path"], registry=registry,
    )
    latency = Histogram(
        "http_request_duration_seconds", "HTTP request latency.",
        ["method", "path"], buckets=BUCKETS, registry=registry,
    )
    known_paths = {"/", "/health", "/metrics"}
    if cfg.debug_endpoints:
        known_paths.add("/debug/error")

    @app.middleware("http")
    async def instrument(request: Request, call_next):
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            log.exception("unhandled exception")
            response = JSONResponse({"error": "internal server error"}, status_code=500)
        elapsed = time.perf_counter() - start

        # Fixed label sets, so scanners cannot inflate cardinality.
        path = request.url.path if request.url.path in known_paths else "other"
        method = request.method if request.method in METHODS else "other"
        status = response.status_code
        requests.labels(method, path, status).inc()
        latency.labels(method, path).observe(elapsed)

        # Probe and scrape traffic is noise unless it fails.
        level = logging.DEBUG if path in ("/health", "/metrics") else logging.INFO
        if status >= 500:
            errors.labels(method, path).inc()
            level = logging.ERROR
        log.log(level, "request", extra={
            "method": request.method, "path": request.url.path,
            "status": status, "duration_ms": round(elapsed * 1000, 3),
        })
        return response

    @app.get("/")
    async def root():
        return {"message": "Hello from DevOps Task!", "status": "running", "version": cfg.version}

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/metrics")
    async def metrics():
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    if cfg.debug_endpoints:
        # Off by default. Used to trigger error spikes when testing alerts.
        @app.get("/debug/error")
        async def debug_error():
            raise RuntimeError("simulated failure")

    return app
