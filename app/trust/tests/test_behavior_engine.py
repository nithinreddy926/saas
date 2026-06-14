import pytest
import numpy as np
from unittest.mock import patch, MagicMock

from app.trust.models import SourceProfile
from app.trust.behavior_engine import BehaviorEngine

@patch("app.trust.behavior_engine.EmbeddingService.encode")
def test_behavior_engine_first_post(mock_encode):
    engine = BehaviorEngine()
    profile = SourceProfile(source_id="user1")
    
    mock_encode.return_value = [np.array([1.0, 0.0])]
    
    score = engine.analyze_drift(profile, "Cooking recipes")
    assert score == 1.0  # Default score remains
    assert profile.post_count == 1
    assert profile.topic_vector == [1.0, 0.0]

@patch("app.trust.behavior_engine.EmbeddingService.encode")
def test_behavior_engine_consistent_post(mock_encode):
    engine = BehaviorEngine()
    profile = SourceProfile(source_id="user1", post_count=1, topic_vector=[1.0, 0.0], behavior_score=1.0)
    
    # Similar topic
    mock_encode.return_value = [np.array([1.0, 0.0])]
    
    score = engine.analyze_drift(profile, "More cooking")
    
    # Cosine sim = 1.0 -> current_behavior_score = 1.0. EMA keeps it at 1.0
    assert score == 1.0
    assert profile.post_count == 2
    assert profile.topic_vector == [1.0, 0.0]

@patch("app.trust.behavior_engine.EmbeddingService.encode")
def test_behavior_engine_drift(mock_encode):
    engine = BehaviorEngine()
    profile = SourceProfile(source_id="user1", post_count=1, topic_vector=[1.0, 0.0], behavior_score=1.0)
    
    # Completely orthogonal topic
    mock_encode.return_value = [np.array([0.0, 1.0])]
    
    score = engine.analyze_drift(profile, "Politics and stuff")
    
    # Cosine sim = 0.0 -> current_behavior_score = 0.5. 
    # EMA: (1.0 * 0.8) + (0.5 * 0.2) = 0.9
    assert score == 0.9
    assert profile.post_count == 2
    
    # Topic vector updates: ( [1.0, 0.0] * 0.9 ) + ( [0.0, 1.0] * 0.1 ) = [0.9, 0.1]
    assert np.allclose(profile.topic_vector, [0.9, 0.1])
