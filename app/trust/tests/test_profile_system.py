from unittest.mock import patch
from app.trust.profile_system import ProfileSystem
from app.trust.repository import InMemoryTrustRepository

@patch("app.trust.behavior_engine.BehaviorEngine.analyze")
@patch("app.trust.bot_detector.BotDetector.analyze")
def test_profile_system_enrichment(mock_bot, mock_drift):
    repo = InMemoryTrustRepository()
    system = ProfileSystem(repository=repo)
    
    # Process new post
    profile, payload = system.process_post(
        source_id="u1",
        text="Hello world",
        context={"time_since_last_post_seconds": 100.0}
    )
    
    assert profile is not None
    assert profile.source_id == "u1"
    assert profile.total_posts_seen == 1
    assert "trust_score" in payload
    assert "confidence" in payload
    
    # Should have recorded a trust event for the first post
    history = repo.get_trust_history("u1")
    assert len(history) == 1
    assert "Initial" in history[0].reason
    
    # Process a second post without drift to see if event is skipped
    profile, payload = system.process_post(
        source_id="u1",
        text="Hello world",
        context={"time_since_last_post_seconds": 100.0}
    )
    
    history = repo.get_trust_history("u1")
    # Score didn't change enough, no new event
    assert len(history) == 1
