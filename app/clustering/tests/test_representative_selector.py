import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

from app.clustering.cluster_models import Cluster, ClusterMember
from app.clustering.representative_selector import RepresentativeSelector
from app.scoring.information_density import ScoreResult

@patch("app.clustering.representative_selector.InformationDensityScorer.score")
def test_representative_selector_priorities(mock_score):
    selector = RepresentativeSelector()
    cluster = Cluster(cluster_id="c1")
    
    base_time = datetime.now(timezone.utc)
    
    m1 = ClusterMember(post_id="1", text="Launch delayed", timestamp=base_time)
    m2 = ClusterMember(post_id="2", text="SpaceX delayed launch due to weather", timestamp=base_time + timedelta(seconds=1))
    
    cluster.add_member(m1)
    cluster.add_member(m2)
    
    # Mock scores: m2 has higher density
    def side_effect(text):
        if text == "Launch delayed":
            return ScoreResult(score=0.2)
        return ScoreResult(score=0.5)
        
    mock_score.side_effect = side_effect
    
    rep = selector.select_representative(cluster)
    assert rep is not None
    assert rep.post_id == "2"

@patch("app.clustering.representative_selector.InformationDensityScorer.score")
def test_representative_selector_length_tiebreaker(mock_score):
    selector = RepresentativeSelector()
    cluster = Cluster(cluster_id="c1")
    base_time = datetime.now(timezone.utc)
    
    m1 = ClusterMember(post_id="1", text="A short post", timestamp=base_time)
    m2 = ClusterMember(post_id="2", text="A much longer post with same score", timestamp=base_time + timedelta(seconds=1))
    
    cluster.add_member(m1)
    cluster.add_member(m2)
    
    # Same density
    mock_score.return_value = ScoreResult(score=0.5)
    
    rep = selector.select_representative(cluster)
    assert rep is not None
    assert rep.post_id == "2"  # Length tiebreaker wins

@patch("app.clustering.representative_selector.InformationDensityScorer.score")
def test_representative_selector_timestamp_tiebreaker(mock_score):
    selector = RepresentativeSelector()
    cluster = Cluster(cluster_id="c1")
    base_time = datetime.now(timezone.utc)
    
    m1 = ClusterMember(post_id="1", text="Same length!", timestamp=base_time)
    m2 = ClusterMember(post_id="2", text="Same length?", timestamp=base_time - timedelta(seconds=1)) # earlier
    
    cluster.add_member(m1)
    cluster.add_member(m2)
    
    # Same density
    mock_score.return_value = ScoreResult(score=0.5)
    
    rep = selector.select_representative(cluster)
    assert rep is not None
    assert rep.post_id == "2"  # Earlier timestamp wins

def test_update_cluster():
    selector = RepresentativeSelector()
    cluster = Cluster(cluster_id="c1")
    
    m1 = ClusterMember(post_id="1", text="Test")
    cluster.add_member(m1)
    
    selector.update_cluster(cluster)
    assert cluster.representative_post is not None
    assert cluster.representative_post.post_id == "1"
