from app.claims.models import CanonicalClaim

class NoveltyDetector:
    """
    Evaluates if a claim is brand new or highly repeated. Future RAG systems care heavily about novelty.
    """
    def is_novel(self, canonical_claim: CanonicalClaim) -> bool:
        if canonical_claim.claim_count <= 1:
            return True
        return False
        
    def get_novelty_score(self, canonical_claim: CanonicalClaim) -> float:
        # High score = high novelty
        if canonical_claim.claim_count == 0:
            return 1.0
        return 1.0 / canonical_claim.claim_count
