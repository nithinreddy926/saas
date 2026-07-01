import numpy as np
from typing import Dict, Any
from app.trust.models import SourceProfile
from app.clustering.embedding_service import EmbeddingService

class BehaviorEngine:
    """
    Detects behavioral drift in three vectors:
    1. Topic Drift (embeddings)
    2. Posting Pattern Drift (frequency)
    3. Language Drift (stylistic/template spam)
    """
    def __init__(self) -> None:
        self.embedding_service = EmbeddingService()

    def analyze(self, profile: SourceProfile, text: str, context: Dict[str, Any], text_embedding: Any = None) -> float:
        topic_consistency = self._analyze_topic_drift(profile, text, text_embedding)
        posting_consistency = self._analyze_posting_drift(profile, context)
        language_consistency = self._analyze_language_drift(text, context)
        
        # Aggregate the consistency metrics
        current_consistency = (topic_consistency * 0.4) + (posting_consistency * 0.4) + (language_consistency * 0.2)
        
        # Exponential Moving Average for behavior score
        profile.behavior_score = (profile.behavior_score * 0.8) + (current_consistency * 0.2)
        profile.behavior_score = max(0.0, min(1.0, profile.behavior_score))
        
        return profile.behavior_score

    def _analyze_topic_drift(self, profile: SourceProfile, text: str, text_embedding: Any = None) -> float:
        if not text.strip():
            return 1.0
            
        if text_embedding is None:
            # Fallback to sync encode if not provided
            embeddings = self.embedding_service._sync_encode_missing([text])
            if len(embeddings) == 0:
                return 1.0
            new_vector = np.array(embeddings[0])
        else:
            new_vector = np.array(text_embedding)
            
        consistency = 1.0
        
        if profile.topic_vector is not None and profile.total_posts_seen > 0:
            past_vector = np.array(profile.topic_vector)
            dot = np.dot(past_vector, new_vector)
            norm_past = np.linalg.norm(past_vector)
            norm_new = np.linalg.norm(new_vector)
            if norm_past > 0 and norm_new > 0:
                sim = float(dot / (norm_past * norm_new))
                consistency = max(0.0, min(1.0, (sim + 1.0) / 2.0))
            
            updated_vector = (past_vector * 0.9) + (new_vector * 0.1)
            profile.topic_vector = updated_vector.tolist()
        else:
            profile.topic_vector = new_vector.tolist()
            
        return consistency

    def _analyze_posting_drift(self, profile: SourceProfile, context: Dict[str, Any]) -> float:
        historical_rate = context.get("historical_posts_per_day", 5)
        current_rate = context.get("current_posts_per_day", 5)
        
        if current_rate > historical_rate * 10 and current_rate > 50:
            return 0.1  # Massive spike
        elif current_rate > historical_rate * 5:
            return 0.5  # Significant spike
        return 1.0

    def _analyze_language_drift(self, text: str, context: Dict[str, Any]) -> float:
        is_template = context.get("is_template_spam", False)
        if is_template:
            return 0.0
        return 1.0
