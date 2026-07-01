from datetime import datetime, timezone
from app.claims.models import ClaimLifecycle

class TemporalEngine:
    """
    Tracks temporal intelligence of claims: age, velocity, and freshness.
    """
    def __init__(self):
        self._lifecycles = {}
        
    def touch(self, claim_id: str) -> ClaimLifecycle:
        now = datetime.now(timezone.utc)
        if claim_id not in self._lifecycles:
            lifecycle = ClaimLifecycle(
                claim_id=claim_id, 
                created_at=now, 
                first_seen=now, 
                last_seen=now, 
                state="NEW", 
                version=1
            )
            self._lifecycles[claim_id] = lifecycle
            return lifecycle
            
        lifecycle = self._lifecycles[claim_id]
        lifecycle.last_seen = now
        return lifecycle
        
    def get_age_seconds(self, claim_id: str) -> float:
        lifecycle = self._lifecycles.get(claim_id)
        if not lifecycle:
            return 0.0
        now = datetime.now(timezone.utc)
        return (now - lifecycle.first_seen).total_seconds()
