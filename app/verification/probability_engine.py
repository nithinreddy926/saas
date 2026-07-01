from typing import Dict, Any, Tuple
import yaml
import logging

logger = logging.getLogger(__name__)

class ProbabilityEngine:
    def __init__(self, config_path: str = "config/verification.yaml"):
        self.config = self._load_config(config_path)
        self.weights = self.config.get("formula", {}).get("weights", {
            "evidence": 0.35,
            "support": 0.25,
            "trust": 0.15,
            "dependency": 0.15,
            "temporal": 0.10
        })

    def _load_config(self, path: str) -> dict:
        try:
            with open(path, "r") as f:
                return yaml.safe_load(f)
        except Exception:
            return {}

    def compute_truth_probability(
        self,
        evidence_score: float,
        support_score: float,
        source_trust_score: float,
        dependency_score: float,
        temporal_score: float,
        contradiction_score: float
    ) -> Tuple[float, list[str]]:
        """
        V2 Implementation: 
        positive_signal = weighted_support
        negative_signal = weighted_contradiction
        truth_probability = normalize(positive_signal - negative_signal)
        """
        positive_signal = (
            self.weights.get("evidence", 0.35) * evidence_score +
            self.weights.get("support", 0.25) * support_score +
            self.weights.get("trust", 0.15) * source_trust_score +
            self.weights.get("dependency", 0.15) * dependency_score +
            self.weights.get("temporal", 0.10) * temporal_score
        )
        
        # Negative signal is modeled via contradiction_score
        negative_signal = contradiction_score * 0.5 # Example dampening

        truth_probability = max(0.0, min(1.0, positive_signal - negative_signal))
        
        factors = []
        if positive_signal > 0.8: factors.append("Strong positive evidence consensus")
        if negative_signal > 0.3: factors.append("Significant contradiction detected")
        if dependency_score < 0.5: factors.append("Weak prerequisite dependency")
        
        return truth_probability, factors

class ConfidenceCalculator:
    def compute_confidence(
        self,
        evidence_count: int,
        source_diversity_score: float,
        trust_diversity: float,
        claim_age_hours: float,
        contradiction_density: float
    ) -> float:
        # Simple MVP formula
        base = 0.5
        base += min(0.2, evidence_count * 0.01)
        base += source_diversity_score * 0.15
        base += trust_diversity * 0.10
        if claim_age_hours > 24: base += 0.05
        base -= contradiction_density * 0.2
        return max(0.0, min(1.0, base))
