from app.trust.bot_detector import BotDetector
from app.trust.models import SourceProfile

def test_bot_detector_follower_ratio():
    detector = BotDetector()
    profile = SourceProfile(source_id="1")
    context = {"followers": 5, "following": 5000}
    
    prob = detector.analyze(profile, context)
    assert prob >= 0.2

def test_bot_detector_cluster_spam():
    detector = BotDetector()
    profile = SourceProfile(source_id="1", bot_probability=0.2)
    context = {"clusters_per_day": 150}
    
    prob = detector.analyze(profile, context)
    assert prob >= 0.7
