import math
import yaml
from pathlib import Path
from typing import Dict
from app.trust.models import SourceProfile

class ScoringEngine:
    """
    Computes trust_score dynamically at runtime via a weighted sum,
    and derives a confidence score based on total posts seen.
    """
    def __init__(self, config_path: str = "config/trust.yaml") -> None:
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
                if data and "trust_weights" in data:
                    self.weights.update(data["trust_weights"])

    def calculate_score(self, profile: SourceProfile) -> Dict[str, float]:
        """
        Returns a dictionary containing 'trust_score' and 'confidence'.
        """
        trust_score = (
            self.weights["historical_accuracy"] * profile.historical_accuracy +
            self.weights["source_authority"] * profile.source_authority +
            self.weights["behavior_score"] * profile.behavior_score +
            self.weights["bot_probability"] * (1.0 - profile.bot_probability)
        )
        trust_score = max(0.0, min(1.0, trust_score))
        
        # Confidence logic
        # 1 post = log10(2)/4 ~ 0.075
        # 9 posts = log10(10)/4 = 0.25
        # 99 posts = log10(100)/4 = 0.50
        # 999 posts = log10(1000)/4 = 0.75
        # 9999 posts = log10(10000)/4 = 1.00
        confidence = min(1.0, math.log10(profile.total_posts_seen + 1) / 4.0)
        
        return {
            "trust_score": trust_score,
            "confidence": confidence
        }
