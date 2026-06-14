from app.trust.models import SourceProfile, ClusterTrust
from app.trust.trust_events import TrustEvent

def test_source_profile_defaults():
    profile = SourceProfile(source_id="user1")
    assert profile.historical_accuracy == 0.5
    assert profile.source_authority == 0.5
    assert profile.behavior_score == 1.0
    assert profile.bot_probability == 0.0
    assert profile.total_posts_seen == 0
    assert profile.trusted_claims == 0
    assert profile.false_claims == 0
    assert profile.evidence_count == 0
    assert profile.topic_vector is None

def test_cluster_trust():
    ct = ClusterTrust(
        cluster_id="c1", 
        cluster_trust_score=0.85, 
        source_count=5, 
        evidence_count=10, 
        average_source_trust=0.80
    )
    assert ct.cluster_id == "c1"
    assert ct.cluster_trust_score == 0.85
    assert ct.evidence_count == 10

def test_trust_event():
    event = TrustEvent(
        source_id="user1",
        previous_score=0.5,
        new_score=0.8,
        reason="Trusted claim verified"
    )
    assert event.source_id == "user1"
    assert event.new_score == 0.8
    assert event.timestamp is not None
