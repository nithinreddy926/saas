from typing import Protocol, List
from app.claims.models import Claim

class ClaimStoreInterface(Protocol):
    def save_claim(self, claim: Claim) -> None:
        ...
    
    def get_claim(self, claim_id: str) -> Claim:
        ...
        
    def get_claims_by_cluster(self, cluster_id: str) -> List[Claim]:
        ...
