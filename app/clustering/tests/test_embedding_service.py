import pytest
from unittest.mock import MagicMock, patch
from app.clustering.embedding_service import EmbeddingService

@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset the EmbeddingService singleton before each test."""
    EmbeddingService.reset_instance()
    yield
    EmbeddingService.reset_instance()

@patch("app.clustering.embedding_service.SentenceTransformer")
def test_embedding_service_singleton(mock_st):
    service1 = EmbeddingService()
    service2 = EmbeddingService()
    assert service1 is service2

@patch("app.clustering.embedding_service.SentenceTransformer")
def test_embedding_service_lazy_loading(mock_st):
    service = EmbeddingService()
    assert service._model is None
    mock_st.assert_not_called()
    
    mock_instance = MagicMock()
    mock_instance.encode.return_value = [[0.1, 0.2]]
    mock_st.return_value = mock_instance

    # Encoding triggers load
    result = service.encode(["test"])
    assert service._model is not None
    mock_st.assert_called_once_with("all-MiniLM-L6-v2")
    assert result == [[0.1, 0.2]]

@patch("app.clustering.embedding_service.SentenceTransformer")
def test_embedding_service_batching_and_caching(mock_st):
    service = EmbeddingService()
    
    mock_instance = MagicMock()
    # Mock encode to return different vectors for different inputs
    # Just return dummy lists as embeddings
    mock_instance.encode.side_effect = lambda texts, **kwargs: [[len(t)] for t in texts]
    mock_st.return_value = mock_instance

    # First batch
    texts1 = ["apple", "banana"]
    res1 = service.encode(texts1)
    
    assert len(res1) == 2
    mock_instance.encode.assert_called_once_with(["apple", "banana"], show_progress_bar=False)

    # Second batch with one cached item
    mock_instance.encode.reset_mock()
    texts2 = ["banana", "cherry"]
    res2 = service.encode(texts2)
    
    assert len(res2) == 2
    # Only "cherry" should be encoded because "banana" is cached
    mock_instance.encode.assert_called_once_with(["cherry"], show_progress_bar=False)
    
    # Check results
    assert res1[1] == res2[0]  # banana embedding matches
    assert res2[1] == [6]  # cherry length

@patch("app.clustering.embedding_service.SentenceTransformer")
def test_embedding_service_cache_eviction(mock_st):
    # Set a tiny cache size
    service = EmbeddingService(cache_size=2)
    
    mock_instance = MagicMock()
    mock_instance.encode.side_effect = lambda texts, **kwargs: [[len(t)] for t in texts]
    mock_st.return_value = mock_instance
    
    service.encode(["A", "B"])
    assert "A" in service._cache
    assert "B" in service._cache
    
    service.encode(["C"])
    assert "C" in service._cache
    assert "B" in service._cache
    assert "A" not in service._cache  # A was evicted
    
    # B was used more recently (implicitly when added, but let's use it)
    service.encode(["B"])
    service.encode(["D"])
    
    assert "D" in service._cache
    assert "B" in service._cache
    assert "C" not in service._cache  # C was evicted instead of B
