from datetime import datetime, timezone
from app.trust.models import SourceProfile
from app.trust.repository import TrustRepository
from app.trust.behavior_engine import BehaviorEngine
from app.trust.bot_detector import BotDetector
from app.trust.scoring_engine import ScoringEngine

class ProfileSystem:
    """
    Orchestrates the enrichment of a source. Acts as the entry point for the Trust Engine.
    """
    def __init__(self, repository: TrustRepository) -> None:
        self.repository = repository
        self.behavior_engine = BehaviorEngine()
        self.bot_detector = BotDetector()
        self.scoring_engine = ScoringEngine()

    def process_post(self, source_id: str, text: str, context: dict) -> tuple[SourceProfile, float]:
        """
        Enriches a source's profile based on a new post and returns the derived trust score.
        """
        profile = self.repository.get_profile(source_id)
        if not profile:
            profile = SourceProfile(source_id=source_id)
            
        # 1. Behavior Analysis (Topic Drift)
        self.behavior_engine.analyze_drift(profile, text)
        
        # 2. Bot Detection
        self.bot_detector.analyze(profile, context)
        
        # 3. Update timestamp
        profile.last_updated = datetime.now(timezone.utc)
        
        # 4. Save to repository
        self.repository.upsert_profile(profile)
        
        # 5. Calculate derived trust at runtime
        trust_score = self.scoring_engine.calculate_score(profile)
        
        return profile, trust_score
