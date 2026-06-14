from app.pipeline.processor import StreamProcessor
from app.ingestion.models import Tweet

def test_stream_processor():
    processor = StreamProcessor()
    
    t1 = Tweet(id="1", text="Breaking: Important news happens today!", author_id="user_A")
    t2 = Tweet(id="2", text="Important news happens today", author_id="user_B")
    
    cluster_results, cluster_trusts = processor.process_stream([t1, t2])
    
    assert len(cluster_results) == 2
    assert len(cluster_trusts) == 1
    
    assert cluster_trusts[0].source_count == 2
    assert cluster_trusts[0].cluster_trust_score > 0.0
