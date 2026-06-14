import pytest
from app.trust.scoring_engine import ScoringEngine
from app.trust.models import SourceProfile

def test_scoring_engine_default_weights():
    engine = ScoringEngine(config_path="non_existent.yaml")
    profile = SourceProfile(source_id="1")
    
    # Defaults: acc=0.5, auth=0.5, beh=1.0, bot=0.0
    # 0.4*0.5 + 0.3*0.5 + 0.2*1.0 + 0.1*(1.0) = 0.2 + 0.15 + 0.2 + 0.1 = 0.65
    res = engine.calculate_score(profile)
    assert round(res["trust_score"], 2) == 0.65
    assert res["confidence"] == 0.0  # total_posts_seen = 0

def test_scoring_engine_confidence():
    engine = ScoringEngine(config_path="non_existent.yaml")
    profile = SourceProfile(source_id="1", total_posts_seen=9)
    
    res = engine.calculate_score(profile)
    # log10(10)/4 = 0.25
    assert res["confidence"] == 0.25

    profile.total_posts_seen = 9999
    res = engine.calculate_score(profile)
    # log10(10000)/4 = 1.0
    assert res["confidence"] == 1.0
    
def test_scoring_engine_with_config(tmp_path):
    # Create a temporary yaml config
    config_file = tmp_path / "trust.yaml"
    config_file.write_text("trust_weights:\n  historical_accuracy: 0.8\n  source_authority: 0.2\n  behavior_score: 0.0\n  bot_probability: 0.0")
    
    engine = ScoringEngine(config_path=str(config_file))
    profile = SourceProfile(source_id="1", historical_accuracy=1.0, source_authority=0.5)
    
    res = engine.calculate_score(profile)
    # 0.8*1.0 + 0.2*0.5 = 0.9
    assert round(res["trust_score"], 2) == 0.90
