import time
from collections import OrderedDict
from threading import RLock
from typing import Optional

from app.scoring.observability import metrics
from app.scoring.resilience import CircuitBreaker, CircuitBreakerOpenException


class TTLCache:
    """Bounded, thread-safe TTL cache used for Redis mock and local fallback."""

    def __init__(self, maxsize: int = 100000, default_ttl: int = 3600) -> None:
        self.maxsize = maxsize
        self.default_ttl = default_ttl
        self.evictions = 0
        self.expirations = 0
        self._data = OrderedDict()
        self._lock = RLock()

    def get(self, key):
        now = time.monotonic()
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at <= now:
                self._data.pop(key, None)
                self.expirations += 1
                return None
            self._data.move_to_end(key)
            return value

    def set(self, key, value, ttl: int | None = None) -> None:
        expires_at = time.monotonic() + (ttl if ttl is not None else self.default_ttl)
        with self._lock:
            self._data[key] = (expires_at, value)
            self._data.move_to_end(key)
            while len(self._data) > self.maxsize:
                self._data.popitem(last=False)
                self.evictions += 1

    def cleanup(self) -> int:
        now = time.monotonic()
        with self._lock:
            stale_keys = [key for key, (expires_at, _) in self._data.items() if expires_at <= now]
            for key in stale_keys:
                self._data.pop(key, None)
                self.expirations += 1
            return len(stale_keys)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()
            self.evictions = 0
            self.expirations = 0

    def stats(self) -> dict:
        with self._lock:
            return {
                "size": len(self._data),
                "maxsize": self.maxsize,
                "evictions": self.evictions,
                "expirations": self.expirations,
            }

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)


class MockRedis:
    """Mock Redis for local execution without a real cluster."""

    def __init__(self) -> None:
        self._cache = TTLCache(maxsize=100000, default_ttl=3600)

    def get(self, key):
        return self._cache.get(key)

    def setex(self, key, ttl, value) -> None:
        self._cache.set(key, value, ttl)


redis_client = MockRedis()
cb = CircuitBreaker(max_failures=5, reset_timeout_ms=5000)
_local_cache = TTLCache(maxsize=100000, default_ttl=3600)


def get_cached_score(text: str) -> Optional[dict]:
    """
    Attempts to fetch from Redis. If Redis is down or circuit is open,
    falls back automatically to local in-memory cache to prevent downtime.
    """
    try:
        def _redis_get():
            return redis_client.get(text)

        result = cb.call(_redis_get)
        if result:
            metrics.record_cache_hit()
            return result
    except CircuitBreakerOpenException:
        pass
    except Exception:
        pass

    cached = _local_cache.get(text)
    if cached is not None:
        metrics.record_cache_hit()
        return cached

    metrics.record_cache_miss()
    return None


def set_cached_score(text: str, score_payload: dict, ttl: int = 3600) -> None:
    """Writes to both local fallback cache and Redis primary."""
    _local_cache.set(text, score_payload, ttl)

    try:
        def _redis_set():
            redis_client.setex(text, ttl, score_payload)

        cb.call(_redis_set)
    except Exception:
        pass


def cache_stats() -> dict:
    return {
        "local": _local_cache.stats(),
        "redis_mock": redis_client._cache.stats(),
    }


def clear_caches() -> None:
    _local_cache.clear()
    redis_client._cache.clear()
