from typing import List, Optional
from app.claims.models import Claim

class ClaimMerger:
    """
    Merges identical claims within a semantic cluster.
    """
    def merge(self, claims: List[Claim]) -> Optional[Claim]:
        if not claims:
            return None
            
        base_claim = claims[0].model_copy(deep=True)
        
        for c in claims[1:]:
            base_claim.supporting_sources.extend(c.supporting_sources)
            base_claim.contradicting_sources.extend(c.contradicting_sources)
            base_claim.entities.extend(c.entities)
            
        base_claim.supporting_sources = list(set(base_claim.supporting_sources))
        base_claim.contradicting_sources = list(set(base_claim.contradicting_sources))
        base_claim.entities = list(set(base_claim.entities))
        
        return base_claim
