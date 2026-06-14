import pytest
import numpy as np
from unittest.mock import patch, MagicMock

from app.ingestion.models import Tweet
from app.clustering.cluster_engine import ClusterEngine
from app.clustering.embedding_service import EmbeddingService

@pytest.fixture(autouse=True)
def reset_services():
    EmbeddingService.reset_instance()
    yield
    EmbeddingService.reset_instance()

def test_cluster_engine_empty_batch():
    engine = ClusterEngine()
    assert engine.process_batch([]) == []

@patch("app.clustering.similarity_engine.SimilarityEngine.compute_batch_similarity")
@patch("app.clustering.embedding_service.EmbeddingService.encode")
def test_cluster_engine_creates_new_cluster(mock_encode, mock_sim):
    # Mock embedding
    mock_encode.return_value = [np.array([1.0, 0.0])]
    # Sim engine won't be called on first item because there are no clusters
    
    engine = ClusterEngine(threshold=0.9)
    t1 = Tweet(id="1", text="Launch delayed")
    
    res = engine.process_post(t1)
    
    assert res.is_new_cluster is True
    assert res.cluster_size_after == 1
    assert len(engine.clusters) == 1
    
    cluster = engine.get_cluster(res.cluster_id)
    assert cluster is not None
    assert cluster.cluster_size == 1
    assert cluster.representative_post.text == "Launch delayed"

@patch("app.clustering.similarity_engine.SimilarityEngine.compute_batch_similarity")
@patch("app.clustering.embedding_service.EmbeddingService.encode")
def test_cluster_engine_adds_to_existing_cluster(mock_encode, mock_sim):
    engine = ClusterEngine(threshold=0.9)
    
    t1 = Tweet(id="1", text="Launch delayed")
    t2 = Tweet(id="2", text="Launch postponed")
    
    mock_encode.side_effect = [
        [np.array([1.0, 0.0])], # for t1
        [np.array([0.9, 0.1])]  # for t2
    ]
    
    # Process t1 (creates cluster)
    res1 = engine.process_post(t1)
    assert res1.is_new_cluster is True
    
    # Process t2 (should group with t1)
    # Mock similarities to return 0.95 which is > 0.9
    mock_sim.return_value = np.array([0.95])
    
    res2 = engine.process_post(t2)
    assert res2.is_new_cluster is False
    assert res2.cluster_id == res1.cluster_id
    assert res2.cluster_size_after == 2
    
    cluster = engine.get_cluster(res1.cluster_id)
    assert cluster.cluster_size == 2
    assert cluster.members[1].text == "Launch postponed"

@patch("app.clustering.similarity_engine.SimilarityEngine.compute_batch_similarity")
@patch("app.clustering.embedding_service.EmbeddingService.encode")
def test_cluster_engine_creates_second_cluster_below_threshold(mock_encode, mock_sim):
    engine = ClusterEngine(threshold=0.9)
    
    t1 = Tweet(id="1", text="Launch delayed")
    t2 = Tweet(id="2", text="Pizza is great")
    
    mock_encode.side_effect = [
        [np.array([1.0, 0.0])], # for t1
        [np.array([0.0, 1.0])]  # for t2
    ]
    
    res1 = engine.process_post(t1)
    
    # Mock similarities to return 0.1 which is < 0.9
    mock_sim.return_value = np.array([0.1])
    
    res2 = engine.process_post(t2)
    assert res2.is_new_cluster is True
    assert res2.cluster_id != res1.cluster_id
    
    assert len(engine.clusters) == 2
