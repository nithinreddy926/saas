from app.claims.models import Claim, ClaimQuality, CanonicalClaim
from app.claims.novelty_detector import NoveltyDetector
from app.claims.temporal_engine import TemporalEngine

class ImportanceEngine:
    """
    Scores claim importance based on reach, trust, velocity, and novelty.
    Separates trivial claims from viral news.
    """
    def __init__(self, temporal_engine: TemporalEngine):
        self.novelty_detector = NoveltyDetector()
        self.temporal_engine = temporal_engine
        
    def score(self, claim: Claim, canonical_claim: CanonicalClaim, quality: ClaimQuality) -> float:
        age_hours = max(1.0, self.temporal_engine.get_age_seconds(claim.claim_id) / 3600)
        
        # Velocity: how fast it accrued sources
        velocity = min(1.0, len(claim.supporting_sources) / age_hours)
        
        novelty = self.novelty_detector.get_novelty_score(canonical_claim)
        
        trust = claim.claim_confidence
        
        importance = (trust * 0.4) + (velocity * 0.3) + (novelty * 0.2) + (quality.quality_score * 0.1)
        return min(1.0, importance)
