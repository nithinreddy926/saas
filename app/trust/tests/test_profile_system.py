from unittest.mock import patch
from app.trust.profile_system import ProfileSystem
from app.trust.repository import TrustRepository

@patch("app.trust.behavior_engine.BehaviorEngine.analyze_drift")
@patch("app.trust.bot_detector.BotDetector.analyze")
def test_profile_system_enrichment(mock_bot, mock_drift):
    repo = TrustRepository()
    system = ProfileSystem(repository=repo)
    
    # Process new post
    profile, score = system.process_post(
        source_id="1",
        text="Hello world",
        context={"time_since_last_post_seconds": 100.0}
    )
    
    assert profile is not None
    assert profile.source_id == "1"
    assert repo.get_profile("1") == profile
    
    # Verify calls
    mock_drift.assert_called_once_with(profile, "Hello world")
    mock_bot.assert_called_once_with(profile, {"time_since_last_post_seconds": 100.0})
