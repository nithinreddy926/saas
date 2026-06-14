from app.trust.cluster_trust import ClusterTrustAggregator
from app.trust.repository import TrustRepository
from app.trust.models import SourceProfile

def test_cluster_trust_aggregator():
    repo = TrustRepository()
    aggregator = ClusterTrustAggregator(repo)
    
    # Empty
    res = aggregator.aggregate("c1", [])
    assert res.cluster_trust_score == 0.0
    assert res.source_count == 0
    
    # Create profiles
    p1 = SourceProfile(source_id="s1", historical_accuracy=1.0, source_authority=1.0)
    p2 = SourceProfile(source_id="s2", historical_accuracy=0.0, source_authority=0.0)
    
    repo.upsert_profile(p1)
    repo.upsert_profile(p2)
    
    # p1 trust = 1.0, p2 trust = 0.2 (due to behavior_score default 1.0 * 0.2)
    res = aggregator.aggregate("c1", ["s1", "s2"])
    
    assert res.source_count == 2
    assert round(res.cluster_trust_score, 2) == 0.60
