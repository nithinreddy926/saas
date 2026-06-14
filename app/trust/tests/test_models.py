from app.trust.models import SourceProfile, ClusterTrust

def test_source_profile_defaults():
    profile = SourceProfile(source_id="user1")
    assert profile.historical_accuracy == 0.5
    assert profile.source_authority == 0.5
    assert profile.behavior_score == 1.0
    assert profile.bot_probability == 0.0
    assert profile.topic_vector is None
    assert profile.post_count == 0

def test_cluster_trust():
    ct = ClusterTrust(cluster_id="c1", cluster_trust_score=0.85, source_count=5)
    assert ct.cluster_id == "c1"
    assert ct.cluster_trust_score == 0.85
    assert ct.source_count == 5
