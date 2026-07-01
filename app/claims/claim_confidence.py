from typing import List
from app.trust.scoring_engine import ScoringEngine
from app.trust.repository import TrustRepository

class ClaimConfidenceEngine:
    """
    Computes claim confidence by aggregating the trust scores of all supporting sources.
    """
    def __init__(self, trust_repo: TrustRepository):
        self.scoring_engine = ScoringEngine()
        self.trust_repo = trust_repo

    def calculate(self, source_ids: List[str]) -> float:
        if not source_ids:
            return 0.0
            
        total = 0.0
        valid_sources = 0
        for sid in source_ids:
            profile = self.trust_repo.get_profile(sid)
            if profile:
                score_data = self.scoring_engine.calculate_score(profile)
                total += score_data["trust_score"]
                valid_sources += 1
                
        if valid_sources == 0:
            return 0.0
            
        confidence = total / valid_sources
        return confidence
