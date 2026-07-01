import time
from typing import Callable, Any
from cachetools import TTLCache

class CircuitBreakerOpenException(Exception):
    pass

class CircuitBreaker:
    def __init__(self, max_failures: int = 5, reset_timeout_ms: int = 5000):
        self.max_failures = max_failures
        self.reset_timeout_ms = reset_timeout_ms
        self.failures = 0
        self.last_failure_time = 0.0
        self.state = "CLOSED" 

    def call(self, func: Callable, *args, **kwargs) -> Any:
        if self.state == "OPEN":
            if (time.time() * 1000 - self.last_failure_time) > self.reset_timeout_ms:
                self.state = "HALF_OPEN"
            else:
                raise CircuitBreakerOpenException("Circuit breaker is OPEN")
                
        try:
            result = func(*args, **kwargs)
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.failures = 0
            return result
        except Exception as e:
            self.failures += 1
            self.last_failure_time = time.time() * 1000
            if self.failures >= self.max_failures:
                self.state = "OPEN"
            raise e

class RateLimiter:
    """
    Token bucket rate limiter using TTLCache to prevent unbounded tenant memory leaks.
    Stale tenants are evicted automatically after 60 seconds.
    """
    def __init__(self, limit_per_minute: int):
        self.limit = limit_per_minute
        self.windows = TTLCache(maxsize=100000, ttl=60)

    def is_allowed(self, tenant_id: str) -> bool:
        current_minute = int(time.time() // 60)
        
        window = self.windows.get(tenant_id)
        if not window or window["minute"] != current_minute:
            window = {"minute": current_minute, "count": 0}
            
        if window["count"] >= self.limit:
            return False
            
        window["count"] += 1
        self.windows[tenant_id] = window
        return True
