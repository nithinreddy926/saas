from app.trust.bot_detector import BotDetector
from app.trust.models import SourceProfile

def test_bot_detector_fast_posting():
    detector = BotDetector()
    profile = SourceProfile(source_id="1")
    
    # Very fast post
    prob = detector.analyze(profile, {"time_since_last_post_seconds": 1.0})
    assert prob == 0.3
    
    # Highly repetitive
    prob = detector.analyze(profile, {"is_highly_repetitive": True})
    assert prob == 0.7

def test_bot_detector_human_timing():
    detector = BotDetector()
    profile = SourceProfile(source_id="1", bot_probability=0.5)
    
    # Normal human timing decreases bot probability
    prob = detector.analyze(profile, {"time_since_last_post_seconds": 600.0})
    assert prob == 0.45
