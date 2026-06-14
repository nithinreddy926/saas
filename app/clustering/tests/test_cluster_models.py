from app.clustering.cluster_models import Cluster, ClusterMember, ClusterResult

def test_cluster_member_creation():
    member = ClusterMember(post_id="1", text="test", similarity_to_representative=0.95)
    assert member.post_id == "1"
    assert member.text == "test"
    assert member.similarity_to_representative == 0.95
    assert member.timestamp is not None

def test_cluster_creation_and_add_member():
    cluster = Cluster(cluster_id="c1")
    assert cluster.cluster_size == 0
    assert cluster.average_similarity == 0.0
    
    m1 = ClusterMember(post_id="p1", text="first", similarity_to_representative=1.0)
    cluster.add_member(m1)
    
    assert cluster.cluster_size == 1
    assert cluster.average_similarity == 1.0
    
    m2 = ClusterMember(post_id="p2", text="second", similarity_to_representative=0.9)
    cluster.add_member(m2)
    
    assert cluster.cluster_size == 2
    assert cluster.average_similarity == 0.95

def test_cluster_result():
    result = ClusterResult(
        post_id="p1",
        cluster_id="c1",
        is_new_cluster=True,
        similarity_score=1.0,
        cluster_size_after=1
    )
    assert result.is_new_cluster is True
    assert result.similarity_score == 1.0
