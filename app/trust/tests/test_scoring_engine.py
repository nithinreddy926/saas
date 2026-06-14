from app.trust.scoring_engine import ScoringEngine
from app.trust.models import SourceProfile

def test_scoring_engine_default():
    engine = ScoringEngine()
    profile = SourceProfile(source_id="1")
    
    # accuracy=0.5, authority=0.5, behavior=1.0, bot=0.0
    # base = (0.5*0.4) + (0.5*0.4) + (1.0*0.2) = 0.2 + 0.2 + 0.2 = 0.6
    # penalty = max(0, 1 - 0) = 1.0
    # trust = 0.6
    assert engine.calculate_score(profile) == 0.6

def test_scoring_engine_high_trust():
    engine = ScoringEngine()
    profile = SourceProfile(
        source_id="1",
        historical_accuracy=1.0,
        source_authority=1.0,
        behavior_score=1.0,
        bot_probability=0.0
    )
    assert engine.calculate_score(profile) == 1.0

def test_scoring_engine_bot_penalty():
    engine = ScoringEngine()
    profile = SourceProfile(
        source_id="1",
        historical_accuracy=1.0,
        source_authority=1.0,
        behavior_score=1.0,
        bot_probability=0.9
    )
    # base = 1.0, penalty = 0.1 -> score = 0.1
    assert round(engine.calculate_score(profile), 2) == 0.1
