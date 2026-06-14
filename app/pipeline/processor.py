from typing import List, Tuple
from app.ingestion.models import Tweet
from app.scoring.information_density import InformationDensityScorer
from app.clustering.cluster_engine import ClusterEngine
from app.clustering.cluster_models import ClusterResult
from app.trust.profile_system import ProfileSystem
from app.trust.repository import InMemoryTrustRepository
from app.trust.cluster_trust import ClusterTrustAggregator, ClusterTrust

class StreamProcessor:
    """
    Orchestrates Phase 1 (Filtering), Phase 2 (Clustering), 
    and Phase 3 (Trust & Credibility) together.
    """
    def __init__(self) -> None:
        self.density_scorer = InformationDensityScorer()
        self.cluster_engine = ClusterEngine(threshold=0.90)
        
        # Phase 3 Dependencies
        self.trust_repo = InMemoryTrustRepository()
        self.trust_system = ProfileSystem(self.trust_repo)
        self.cluster_trust_aggregator = ClusterTrustAggregator(self.trust_repo)

    def process_stream(self, tweets: List[Tweet]) -> Tuple[List[ClusterResult], List[ClusterTrust]]:
        # Phase 1: Density Scoring & Filtering
        filtered_tweets = []
        for tweet in tweets:
            score = self.density_scorer.score(tweet.text).score
            if score >= 0.2:  # Simulated threshold
                filtered_tweets.append(tweet)

        # Phase 2: Semantic Clustering
        cluster_results = self.cluster_engine.process_batch(filtered_tweets)

        # Phase 3: Trust Enrichment
        for tweet in filtered_tweets:
            author_id = tweet.author_id or "anonymous"
            self.trust_system.process_post(
                source_id=author_id,
                text=tweet.text,
                context={}
            )

        # Phase 3: Cluster Trust Aggregation
        active_clusters = self.cluster_engine.get_all_clusters()
        cluster_trusts: List[ClusterTrust] = []
        for cluster in active_clusters:
            # Extract all source IDs from members
            source_ids = [m.metadata.get("author_id", "anonymous") for m in cluster.members]
            ct = self.cluster_trust_aggregator.aggregate(cluster.cluster_id, source_ids)
            cluster_trusts.append(ct)

        return cluster_results, cluster_trusts
