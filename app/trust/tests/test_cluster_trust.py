from app.trust.cluster_trust import ClusterTrustAggregator
from app.trust.repository import InMemoryTrustRepository
from app.trust.models import SourceProfile

def test_cluster_trust_aggregator_with_evidence():
    repo = InMemoryTrustRepository()
    aggregator = ClusterTrustAggregator(repo)
    
    # Create profiles
    p1 = SourceProfile(source_id="s1", historical_accuracy=1.0, source_authority=1.0, evidence_count=50)
    p2 = SourceProfile(source_id="s2", historical_accuracy=0.0, source_authority=0.0, evidence_count=10)
    
    repo.update_profile(p1)
    repo.update_profile(p2)
    
    res = aggregator.aggregate("c1", ["s1", "s2"])
    
    assert res.source_count == 2
    assert res.evidence_count == 60
    assert res.cluster_trust_score > 0.0
    assert res.average_source_trust == res.cluster_trust_score
