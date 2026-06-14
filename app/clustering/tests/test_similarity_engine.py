import pytest
import numpy as np
from unittest.mock import MagicMock, patch
from app.clustering.similarity_engine import SimilarityEngine

def test_similarity_vectors():
    engine = SimilarityEngine()
    
    vec_a = np.array([1.0, 0.0])
    vec_b = np.array([1.0, 0.0])
    assert engine.compute_similarity_vectors(vec_a, vec_b) == 1.0
    
    vec_c = np.array([0.0, 1.0])
    assert engine.compute_similarity_vectors(vec_a, vec_c) == 0.0
    
    vec_d = np.array([1.0, 1.0])
    # dot is 1, norm_a is 1, norm_d is sqrt(2) -> 1 / sqrt(2) ~ 0.707
    similarity = engine.compute_similarity_vectors(vec_a, vec_d)
    assert 0.70 < similarity < 0.71

def test_similarity_batch():
    engine = SimilarityEngine()
    
    query = np.array([1.0, 0.0])
    targets = np.array([
        [1.0, 0.0],
        [0.0, 1.0],
        [1.0, 1.0]
    ])
    
    similarities = engine.compute_batch_similarity(query, targets)
    assert len(similarities) == 3
    assert similarities[0] == 1.0
    assert similarities[1] == 0.0
    assert 0.70 < similarities[2] < 0.71

def test_zero_vectors():
    engine = SimilarityEngine()
    vec_zero = np.array([0.0, 0.0])
    vec_a = np.array([1.0, 0.0])
    
    assert engine.compute_similarity_vectors(vec_zero, vec_a) == 0.0
    assert engine.compute_similarity_vectors(vec_a, vec_zero) == 0.0
    
    batch_sims = engine.compute_batch_similarity(vec_zero, np.array([[1.0, 0.0]]))
    assert batch_sims[0] == 0.0

@patch("app.clustering.similarity_engine.EmbeddingService")
def test_similarity_texts(mock_embedding_service_class):
    mock_service = MagicMock()
    # Return two orthogonal vectors
    mock_service.encode.return_value = [np.array([1.0, 0.0]), np.array([0.0, 1.0])]
    mock_embedding_service_class.return_value = mock_service
    
    engine = SimilarityEngine()
    engine._embedding_service = mock_service
    
    sim = engine.compute_similarity_texts("Launch delayed", "Pizza is good")
    mock_service.encode.assert_called_once_with(["Launch delayed", "Pizza is good"])
    assert sim == 0.0
