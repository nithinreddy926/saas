from typing import Dict, List, Optional
from app.claims.models import Claim
from app.claims.interfaces import ClaimStoreInterface

class InMemoryClaimRepository(ClaimStoreInterface):
    """
    In-memory storage for claims. Later to be expanded to SQLite.
    """
    def __init__(self):
        self._claims: Dict[str, Claim] = {}
        
    def save_claim(self, claim: Claim) -> None:
        self._claims[claim.claim_id] = claim
        
    def get_claim(self, claim_id: str) -> Optional[Claim]:
        return self._claims.get(claim_id)
        
    def get_claims_by_cluster(self, cluster_id: str) -> List[Claim]:
        return [c for c in self._claims.values() if c.cluster_id == cluster_id]
        
    def get_all_claims(self) -> List[Claim]:
        return list(self._claims.values())
