from app.analytics.compression_metrics import CompressionMetrics
from app.clustering.cluster_models import Cluster, ClusterMember

def test_compression_metrics_empty():
    metrics = CompressionMetrics()
    res = metrics.get_metrics()
    assert res["original_posts"] == 0
    assert res["clusters"] == 0
    assert res["compression"] == 0.0

def test_compression_metrics_calculation():
    metrics = CompressionMetrics()
    
    c1 = Cluster(cluster_id="c1")
    m1 = ClusterMember(post_id="1", text="This is a test post.")
    m2 = ClusterMember(post_id="2", text="This is another test.")
    
    c1.add_member(m1)
    c1.add_member(m2)
    c1.representative_post = m1
    
    metrics.update_from_cluster_engine([c1])
    
    res = metrics.get_metrics()
    assert res["original_posts"] == 2
    assert res["clusters"] == 1
    # Compression: 1 - (1/2) = 50%
    assert res["compression"] == 50.0
    
    # Tokens: m1 has 5, m2 has 4. Total = 9. Representative = 5.
    # Token reduction: 1 - (5/9) = 44.44%
    assert res["token_reduction_percentage"] == 44.44

def test_compression_metrics_no_tokens():
    metrics = CompressionMetrics()
    c1 = Cluster(cluster_id="c1")
    m1 = ClusterMember(post_id="1", text="...")
    c1.add_member(m1)
    c1.representative_post = m1
    
    metrics.update_from_cluster_engine([c1])
    res = metrics.get_metrics()
    
    assert res["token_reduction_percentage"] == 0.0
