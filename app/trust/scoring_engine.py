from app.trust.models import SourceProfile

class ScoringEngine:
    """
    Computes the trust_score dynamically at runtime via a weighted sum 
    of historical_accuracy, source_authority, behavior_score, and bot_probability.
    """
    def calculate_score(self, profile: SourceProfile) -> float:
        """
        Derives the trust score.
        Formula:
        Base trust = (accuracy * 0.4) + (authority * 0.4) + (behavior * 0.2)
        Bot penalty = reduce trust drastically if bot probability is high.
        """
        base_trust = (
            (profile.historical_accuracy * 0.4) +
            (profile.source_authority * 0.4) +
            (profile.behavior_score * 0.2)
        )
        
        # Bot probability heavily penalizes trust.
        # e.g., if bot_prob is 0.9, penalty multiplier is 0.1
        penalty_multiplier = max(0.0, 1.0 - profile.bot_probability)
        
        trust_score = base_trust * penalty_multiplier
        return max(0.0, min(1.0, trust_score))
