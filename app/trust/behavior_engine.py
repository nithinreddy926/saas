import numpy as np
from app.trust.models import SourceProfile
from app.clustering.embedding_service import EmbeddingService

class BehaviorEngine:
    """
    Detects topic drift by comparing semantic embeddings (Topic Vectors) 
    of past posts versus new posts via Cosine Distance.
    """
    def __init__(self) -> None:
        self.embedding_service = EmbeddingService()

    def analyze_drift(self, profile: SourceProfile, new_text: str) -> float:
        """
        Calculates the behavior score (1.0 = consistent, 0.0 = suspicious drift).
        Updates the profile's topic_vector incrementally.
        """
        # Ensure we have text to analyze
        if not new_text or not new_text.strip():
            return profile.behavior_score
            
        embeddings = self.embedding_service.encode([new_text])
        if not embeddings:
            return profile.behavior_score
            
        new_vector = np.array(embeddings[0])
        
        if profile.topic_vector is not None and profile.post_count > 0:
            past_vector = np.array(profile.topic_vector)
            
            dot = np.dot(past_vector, new_vector)
            norm_past = np.linalg.norm(past_vector)
            norm_new = np.linalg.norm(new_vector)
            
            if norm_past > 0 and norm_new > 0:
                similarity = float(dot / (norm_past * norm_new))
            else:
                similarity = 1.0
                
            # Map cosine similarity [-1.0, 1.0] to behavior score [0.0, 1.0]
            # A score of 0 indicates complete opposite topic drift.
            # A score of 1 indicates perfectly consistent topic.
            current_behavior_score = max(0.0, min(1.0, (similarity + 1.0) / 2.0))
            
            # Exponential Moving Average (EMA) to prevent a single out-of-character post 
            # from completely ruining the behavior score.
            profile.behavior_score = (profile.behavior_score * 0.8) + (current_behavior_score * 0.2)
            
            # Update topic vector using EMA to adapt to slow topic evolution
            updated_vector = (past_vector * 0.9) + (new_vector * 0.1)
            profile.topic_vector = updated_vector.tolist()
            profile.post_count += 1
        else:
            # First post establishes the baseline topic
            profile.topic_vector = new_vector.tolist()
            profile.post_count = 1
            # Keep default behavior_score (typically 1.0)
            
        return profile.behavior_score
