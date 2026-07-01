import json
from datetime import datetime

class MockPrometheusMetrics:
    """
    Simulates a Prometheus metric endpoint without unbounded Python lists.
    Guarantees O(1) memory footprint for metrics.
    """
    def __init__(self):
        self.latency_sum = 0.0
        self.latency_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.errors_total = 0
        self.suspicious_payloads = 0

    def record_latency(self, latency_ms: float, is_batch: bool = False):
        self.latency_sum += latency_ms
        self.latency_count += 1

    def record_cache_hit(self):
        self.cache_hits += 1

    def record_cache_miss(self):
        self.cache_misses += 1

    def record_error(self):
        self.errors_total += 1
        
    def record_suspicious(self):
        self.suspicious_payloads += 1

metrics = MockPrometheusMetrics()

def structured_log(level: str, tenant: str, message: str, **kwargs):
    """
    Outputs JSON structured logs. Safe against injection.
    """
    log_entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "level": level.upper(),
        "tenant": str(tenant)[:50], # Sanitize
        "message": str(message)[:500] # Truncate untrusted
    }
    # Clean untrusted kwargs
    clean_kwargs = {k: str(v)[:500] for k, v in kwargs.items()}
    log_entry.update(clean_kwargs)
    print(json.dumps(log_entry))
