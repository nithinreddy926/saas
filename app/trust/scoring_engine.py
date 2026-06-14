import math
import yaml
from pathlib import Path
from typing import Dict, Any
from app.trust.models import SourceProfile, TrustExplanation

class ScoringEngine:
    """
    Computes trust_score dynamically at runtime via a weighted sum,
    derives a confidence score based on total posts seen,
    and returns a TrustExplanation object to make the calculation explainable.
    """
    def __init__(self, config_path: str = "config/trust.yaml") -> None:
        self.formula_version = 1
        self.weights = {
            "historical_accuracy": 0.40,
            "source_authority": 0.30,
            "behavior_score": 0.20,
            "bot_probability": 0.10
        }
        self._load_config(config_path)

    def _load_config(self, config_path: str) -> None:
        path = Path(config_path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if data:
                    self.formula_version = data.get("formula_version", self.formula_version)
                    if "trust_weights" in data:
                        self.weights.update(data["trust_weights"])

    def calculate_score(self, profile: SourceProfile) -> Dict[str, Any]:
        """
        Returns a dictionary containing 'trust_score', 'confidence', and 'explanation'.
        """
        hist_score = self.weights["historical_accuracy"] * profile.historical_accuracy
        auth_score = self.weights["source_authority"] * profile.source_authority
        beh_score = self.weights["behavior_score"] * profile.behavior_score
        
        bot_penalty_value = self.weights["bot_probability"] * profile.bot_probability
        # Bot component is positive trust contribution when bot_probability is 0
        bot_contribution = self.weights["bot_probability"] * (1.0 - profile.bot_probability)
        
        trust_score = hist_score + auth_score + beh_score + bot_contribution
        trust_score = max(0.0, min(1.0, trust_score))
        
        confidence = min(1.0, math.log10(profile.total_posts_seen + 1) / 4.0)
        
        explanation = TrustExplanation(
            historical_accuracy_score=hist_score,
            source_authority_score=auth_score,
            behavior_score=beh_score,
            bot_penalty=bot_penalty_value,
            final_trust_score=trust_score
        )
        
        return {
            "trust_score": trust_score,
            "confidence": confidence,
            "explanation": explanation.model_dump()
        }
