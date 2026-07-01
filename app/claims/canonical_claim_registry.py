from typing import Dict
from app.claims.models import CanonicalClaim
import uuid

class CanonicalClaimRegistry:
    """
    Maps many distinct claim variations to a single, persistent CanonicalClaim ID.
    """
    def __init__(self):
        self._registry: Dict[str, CanonicalClaim] = {}
        self._text_index: Dict[str, str] = {}

    def get_or_create(self, normalized_text: str) -> CanonicalClaim:
        if normalized_text in self._text_index:
            cc_id = self._text_index[normalized_text]
            cc = self._registry[cc_id]
            cc.claim_count += 1
            return cc
            
        cc_id = f"CC_{uuid.uuid4().hex[:8]}"
        cc = CanonicalClaim(
            canonical_claim_id=cc_id,
            canonical_text=normalized_text,
            claim_count=1
        )
        self._registry[cc_id] = cc
        self._text_index[normalized_text] = cc_id
        return cc
