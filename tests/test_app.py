import json
import logging
import sys

import pytest
from fastapi.testclient import TestClient

from app.__main__ import healthcheck
from app.config import Config, load_config
from app.logs import JsonFormatter
from app.main import create_app


def client(**kwargs) -> TestClient:
    return TestClient(create_app(Config(**kwargs)))


def test_root():
    res = client(version="1.2.3").get("/")
    assert res.status_code == 200
    assert res.json() == {
        "message": "Hello from DevOps Task!", "status": "running", "version": "1.2.3",
    }


def test_health():
    assert client().get("/health").json() == {"status": "ok"}


def test_metrics_count_requests_errors_and_latency():
    c = client(debug_endpoints=True)
    c.get("/")
    c.get("/random-scan")
    assert c.get("/debug/error").status_code == 500
    body = c.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/",status="200"} 1.0' in body
    assert 'http_requests_total{method="GET",path="other",status="404"} 1.0' in body
    assert 'http_request_errors_total{method="GET",path="/debug/error"} 1.0' in body
    assert "http_request_duration_seconds_bucket" in body


def test_debug_endpoint_disabled_by_default():
    assert client().get("/debug/error").status_code == 404


def test_load_config():
    cfg = load_config({"PORT": "9000", "LOG_LEVEL": "debug", "APP_ENV": "staging"})
    assert (cfg.port, cfg.log_level, cfg.env) == (9000, "DEBUG", "staging")


@pytest.mark.parametrize("env", [{"PORT": "x"}, {"PORT": "70000"}, {"LOG_LEVEL": "loud"}])
def test_load_config_rejects_bad_values(env):
    with pytest.raises(ValueError):
        load_config(env)


def test_logs_are_single_line_json():
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        record = logging.LogRecord("app", logging.ERROR, "", 0, "failed", None, sys.exc_info())
    record.path = "/x"
    line = JsonFormatter(Config(env="test")).format(record)
    assert "\n" not in line
    entry = json.loads(line)
    assert (entry["level"], entry["env"], entry["path"]) == ("ERROR", "test", "/x")
    assert "boom" in entry["exception"]


def test_healthcheck_fails_when_nothing_listens():
    assert healthcheck(1) == 1
