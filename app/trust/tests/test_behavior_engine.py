import pytest
import numpy as np
from unittest.mock import patch

from app.trust.models import SourceProfile
from app.trust.behavior_engine import BehaviorEngine

@patch("app.trust.behavior_engine.EmbeddingService.encode")
def test_behavior_engine_drift(mock_encode):
    engine = BehaviorEngine()
    profile = SourceProfile(source_id="u1", total_posts_seen=1, topic_vector=[1.0, 0.0], behavior_score=1.0)
    
    # Topic drift: [0.0, 1.0] is orthogonal
    mock_encode.return_value = [np.array([0.0, 1.0])]
    
    # Context indicates normal posting and no template spam
    context = {"historical_posts_per_day": 5, "current_posts_per_day": 5, "is_template_spam": False}
    
    score = engine.analyze(profile, "New topic", context)
    
    # Topic Consistency: sim=0.0 -> 0.5
    # Posting: 1.0
    # Language: 1.0
    # Current = (0.5 * 0.4) + (1.0 * 0.4) + (1.0 * 0.2) = 0.2 + 0.4 + 0.2 = 0.8
    # EMA: (1.0 * 0.8) + (0.8 * 0.2) = 0.8 + 0.16 = 0.96
    assert round(score, 2) == 0.96

@patch("app.trust.behavior_engine.EmbeddingService.encode")
def test_behavior_engine_posting_drift(mock_encode):
    engine = BehaviorEngine()
    profile = SourceProfile(source_id="u1", behavior_score=1.0)
    
    # Topic stays same
    mock_encode.return_value = [np.array([1.0, 0.0])]
    profile.topic_vector = [1.0, 0.0]
    profile.total_posts_seen = 1
    
    # Massive posting spike
    context = {"historical_posts_per_day": 5, "current_posts_per_day": 100, "is_template_spam": False}
    
    score = engine.analyze(profile, "Same topic", context)
    
    # Topic: 1.0
    # Posting: 0.1
    # Language: 1.0
    # Current = (1.0 * 0.4) + (0.1 * 0.4) + (1.0 * 0.2) = 0.4 + 0.04 + 0.2 = 0.64
    # EMA: (1.0 * 0.8) + (0.64 * 0.2) = 0.8 + 0.128 = 0.928
    assert round(score, 3) == 0.928

@patch("app.trust.behavior_engine.EmbeddingService.encode")
def test_behavior_engine_language_drift(mock_encode):
    engine = BehaviorEngine()
    profile = SourceProfile(source_id="u1", behavior_score=1.0)
    mock_encode.return_value = [np.array([1.0, 0.0])]
    profile.topic_vector = [1.0, 0.0]
    profile.total_posts_seen = 1
    
    # Template spam
    context = {"historical_posts_per_day": 5, "current_posts_per_day": 5, "is_template_spam": True}
    
    score = engine.analyze(profile, "Buy crypto!", context)
    
    # Topic: 1.0
    # Posting: 1.0
    # Language: 0.0
    # Current = (1.0 * 0.4) + (1.0 * 0.4) + (0.0 * 0.2) = 0.8
    # EMA = 0.8 + 0.16 = 0.96
    assert round(score, 2) == 0.96
