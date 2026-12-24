"""Optional Redis cache keyed by SHA-256 input hash (no-op when REDIS_URL is unset)."""

import hashlib
import json
import logging

from app.config import REDIS_URL

logger = logging.getLogger("deskmind")


def make_cache_key(prefix: str, payload: str) -> str:
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"deskmind:{prefix}:{digest}"


class OptionalRedisCache:
    def __init__(self, url: str | None = None, client=None, ttl_seconds: int = 3600):
        self.ttl_seconds = ttl_seconds
        self.hits = 0
        self.misses = 0
        self.errors = 0
        if client is not None:
            self._client = client
        elif url:
            import redis

            self._client = redis.Redis.from_url(url, decode_responses=True)
        else:
            self._client = None

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def get_json(self, prefix: str, payload: str):
        if not self._client:
            return None
        key = make_cache_key(prefix, payload)
        try:
            raw = self._client.get(key)
        except Exception as exc:
            self.errors += 1
            logger.warning("Redis cache get failed (%s); falling back to uncached lookup", exc)
            return None
        if raw is None:
            self.misses += 1
            return None
        self.hits += 1
        from app.observability import CACHE_HITS

        CACHE_HITS.inc()
        return json.loads(raw)

    def set_json(self, prefix: str, payload: str, value) -> None:
        if not self._client:
            return
        key = make_cache_key(prefix, payload)
        try:
            self._client.setex(key, self.ttl_seconds, json.dumps(value))
        except Exception as exc:
            self.errors += 1
            logger.warning("Redis cache set failed (%s); continuing without caching", exc)


cache = OptionalRedisCache(url=REDIS_URL or None)
