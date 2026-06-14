from datetime import datetime, timezone
from typing import Dict, Any, Tuple
from app.trust.models import SourceProfile
from app.trust.trust_events import TrustEvent
from app.trust.repository import TrustRepository
from app.trust.behavior_engine import BehaviorEngine
from app.trust.bot_detector import BotDetector
from app.trust.scoring_engine import ScoringEngine

class ProfileSystem:
    """
    Orchestrates source enrichment, signal updates, and trust calculation.
    """
    def __init__(self, repository: TrustRepository) -> None:
        self.repository = repository
        self.behavior_engine = BehaviorEngine()
        self.bot_detector = BotDetector()
        self.scoring_engine = ScoringEngine()

    def process_post(self, source_id: str, text: str, context: Dict[str, Any]) -> Tuple[SourceProfile, Dict[str, float]]:
        """
        Enriches a source's profile and returns the profile and the dynamic trust/confidence payload.
        """
        profile = self.repository.get_profile(source_id)
        if not profile:
            profile = SourceProfile(source_id=source_id)
            
        # Evaluate previous score
        prev_payload = self.scoring_engine.calculate_score(profile)
        prev_trust = prev_payload["trust_score"]
            
        # Signal updates
        self.behavior_engine.analyze(profile, text, context)
        self.bot_detector.analyze(profile, context)
        
        profile.total_posts_seen += 1
        profile.last_updated = datetime.now(timezone.utc)
        
        # Recalculate
        new_payload = self.scoring_engine.calculate_score(profile)
        new_trust = new_payload["trust_score"]
        
        # Log Trust Event if there's a meaningful change or first interaction
        if abs(new_trust - prev_trust) >= 0.05 or profile.total_posts_seen == 1:
            reason = "Initial profile creation" if profile.total_posts_seen == 1 else "Behavior/Bot signal updates triggered score adjustment"
            event = TrustEvent(
                source_id=source_id,
                previous_score=prev_trust,
                new_score=new_trust,
                reason=reason
            )
            self.repository.record_trust_event(event)
            
        self.repository.update_profile(profile)
        
        return profile, new_payload
