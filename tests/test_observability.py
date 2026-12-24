import json
import logging

from fastapi.testclient import TestClient

from app.api.main import app
from app.cache import OptionalRedisCache
from app.observability import CACHE_HITS, LLM_ERRORS, JsonFormatter, request_id_var


class _FakeRedis:
    def __init__(self):
        self.store: dict[str, str] = {}

    def get(self, key: str):
        return self.store.get(key)

    def setex(self, key: str, _ttl: int, value: str):
        self.store[key] = value


def test_json_formatter_includes_request_id():
    token = request_id_var.set("req-123")
    try:
        record = logging.LogRecord("deskmind", logging.INFO, __file__, 1, "hello", (), None)
        parsed = json.loads(JsonFormatter().format(record))
        assert parsed["request_id"] == "req-123"
        assert parsed["message"] == "hello"
        assert parsed["level"] == "INFO"
    finally:
        request_id_var.reset(token)


def test_metrics_endpoint_and_request_id_header():
    with TestClient(app) as client:
        resp = client.get("/health", headers={"X-Request-ID": "trace-abc"})
        assert resp.headers["X-Request-ID"] == "trace-abc"
        metrics_resp = client.get("/metrics")
        assert metrics_resp.status_code == 200
        body = metrics_resp.text
        assert "deskmind_http_requests_total" in body
        assert "deskmind_http_request_duration_seconds" in body
        assert "deskmind_llm_errors_total" in body
        assert "deskmind_cache_hits_total" in body


def test_cache_hit_and_llm_error_metrics_increment(monkeypatch):
    before_hits = CACHE_HITS._value.get()
    cache = OptionalRedisCache(client=_FakeRedis())
    cache.set_json("kb", "k1", [{"ok": True}])
    assert cache.get_json("kb", "k1") == [{"ok": True}]
    assert CACHE_HITS._value.get() == before_hits + 1

    before_errors = LLM_ERRORS.labels(task="triage")._value.get()

    def boom(_prompt):
        raise RuntimeError("upstream timeout")

    monkeypatch.setattr("app.triage._call_openai", boom)
    with TestClient(app) as client:
        resp = client.post("/triage", json={"subject": "Crash", "body": "App crashes on launch."})
        assert resp.status_code == 502
    assert LLM_ERRORS.labels(task="triage")._value.get() == before_errors + 1
