from datetime import datetime, timezone
from typing import List
from app.claims.models import ClaimVersion

class ClaimEvolutionTracker:
    """
    Maintains a granular version history of claims as details change.
    """
    def __init__(self):
        self._versions = {}
        
    def record_update(self, claim_id: str) -> ClaimVersion:
        if claim_id not in self._versions:
            self._versions[claim_id] = []
            
        version_num = len(self._versions[claim_id]) + 1
        cv = ClaimVersion(claim_id=claim_id, version=version_num, timestamp=datetime.now(timezone.utc))
        self._versions[claim_id].append(cv)
        return cv
        
    def get_history(self, claim_id: str) -> List[ClaimVersion]:
        return self._versions.get(claim_id, [])
