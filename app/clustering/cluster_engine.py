import uuid
from typing import List, Dict, Tuple, Optional
import numpy as np

from app.ingestion.models import Tweet
from app.clustering.embedding_service import EmbeddingService
from app.clustering.similarity_engine import SimilarityEngine
from app.clustering.cluster_models import Cluster, ClusterMember, ClusterResult

class ClusterEngine:
    """
    Core engine for semantic clustering. Receives incoming posts, 
    compares them to existing clusters, and groups or creates new clusters.
    """
    def __init__(self, threshold: float = 0.90) -> None:
        self.threshold = threshold
        self.clusters: Dict[str, Cluster] = {}
        
        # Parallel arrays for fast batch similarity computation
        self._cluster_ids: List[str] = []
        self._cluster_embeddings: List[np.ndarray] = []
        
        self.embedding_service = EmbeddingService()
        self.similarity_engine = SimilarityEngine(default_threshold=threshold)

    def process_post(self, tweet: Tweet) -> ClusterResult:
        """Process a single post."""
        return self.process_batch([tweet])[0]

    def process_batch(self, tweets: List[Tweet]) -> List[ClusterResult]:
        """
        Process a batch of tweets. Generates embeddings and assigns them 
        to existing or new clusters based on the similarity threshold.
        """
        if not tweets:
            return []
            
        texts = [t.text for t in tweets]
        embeddings = self.embedding_service.encode(texts)
        
        results: List[ClusterResult] = []
        for i, tweet in enumerate(tweets):
            emb = embeddings[i]
            
            # Find best match among existing clusters
            best_cluster_id, max_sim = self._find_best_match(emb)
            
            if max_sim >= self.threshold and best_cluster_id:
                # Add to existing cluster
                cluster = self.clusters[best_cluster_id]
                member = ClusterMember(
                    post_id=tweet.id,
                    text=tweet.text,
                    similarity_to_representative=max_sim,
                    metadata={"author_id": tweet.author_id, "original_created_at": tweet.created_at}
                )
                cluster.add_member(member)
                
                results.append(ClusterResult(
                    post_id=tweet.id,
                    cluster_id=best_cluster_id,
                    is_new_cluster=False,
                    similarity_score=max_sim,
                    cluster_size_after=cluster.cluster_size
                ))
            else:
                # Create new cluster
                new_cluster_id = str(uuid.uuid4())
                member = ClusterMember(
                    post_id=tweet.id,
                    text=tweet.text,
                    similarity_to_representative=1.0,
                    metadata={"author_id": tweet.author_id, "original_created_at": tweet.created_at}
                )
                
                new_cluster = Cluster(
                    cluster_id=new_cluster_id,
                    representative_post=member
                )
                new_cluster.add_member(member)
                
                self.clusters[new_cluster_id] = new_cluster
                self._cluster_ids.append(new_cluster_id)
                self._cluster_embeddings.append(emb)
                
                results.append(ClusterResult(
                    post_id=tweet.id,
                    cluster_id=new_cluster_id,
                    is_new_cluster=True,
                    similarity_score=1.0,
                    cluster_size_after=1
                ))
                
        return results

    def _find_best_match(self, query_emb: np.ndarray) -> Tuple[Optional[str], float]:
        """Find the cluster with the highest cosine similarity to the query embedding."""
        if not self._cluster_embeddings:
            return None, 0.0
            
        # Stack into matrix for batch computation
        target_matrix = np.stack(self._cluster_embeddings)
        similarities = self.similarity_engine.compute_batch_similarity(query_emb, target_matrix)
        
        best_idx = int(np.argmax(similarities))
        max_sim = float(similarities[best_idx])
        
        return self._cluster_ids[best_idx], max_sim
        
    def get_cluster(self, cluster_id: str) -> Optional[Cluster]:
        """Retrieve a specific cluster by ID."""
        return self.clusters.get(cluster_id)
        
    def get_all_clusters(self) -> List[Cluster]:
        """Retrieve all active clusters."""
        return list(self.clusters.values())
