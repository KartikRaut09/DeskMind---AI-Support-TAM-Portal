"""Structured JSON logging with request IDs and Prometheus metrics."""

import contextvars
import json
import logging
from datetime import datetime, timezone

from prometheus_client import Counter, Histogram

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

HTTP_REQUESTS = Counter(
    "deskmind_http_requests_total",
    "Total HTTP requests handled by DeskMind API.",
    ["method", "path", "status"],
)
HTTP_LATENCY = Histogram(
    "deskmind_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    ["method", "path"],
)
LLM_ERRORS = Counter(
    "deskmind_llm_errors_total",
    "Total errors raised during LLM calls.",
    ["task"],
)
CACHE_HITS = Counter(
    "deskmind_cache_hits_total",
    "Total retrieval cache hits.",
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get(),
            "message": record.getMessage(),
        }
        return json.dumps(payload)


def configure_json_logging() -> logging.Logger:
    logger = logging.getLogger("deskmind")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
