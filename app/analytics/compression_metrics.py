import re

class CompressionMetrics:
    """
    Measures the efficiency of the Semantic Clustering Engine.
    Tracks post counts and estimates token reduction.
    """
    def __init__(self) -> None:
        self.original_posts = 0
        self.clusters = 0
        self.original_tokens = 0
        self.cluster_tokens = 0
        self._word_pattern = re.compile(r'\w+')

    def _estimate_tokens(self, text: str) -> int:
        """Estimate tokens simply by word count."""
        return len(self._word_pattern.findall(text))

    def update_from_cluster_engine(self, engine_clusters: list) -> None:
        """
        Calculates metrics based on the current state of the ClusterEngine's clusters.
        engine_clusters: List[Cluster]
        """
        self.original_posts = 0
        self.clusters = len(engine_clusters)
        self.original_tokens = 0
        self.cluster_tokens = 0

        for cluster in engine_clusters:
            self.original_posts += cluster.cluster_size
            
            # Count original tokens from all members
            for member in cluster.members:
                self.original_tokens += self._estimate_tokens(member.text)
                
            # Count cluster tokens from representative post only
            if cluster.representative_post:
                self.cluster_tokens += self._estimate_tokens(cluster.representative_post.text)

    def get_metrics(self) -> dict[str, float]:
        """Returns the calculated metrics."""
        if self.original_posts == 0:
            return {
                "original_posts": 0,
                "clusters": 0,
                "compression": 0.0,
                "token_reduction_percentage": 0.0
            }

        compression_ratio = 100.0 * (1.0 - (self.clusters / self.original_posts))
        
        if self.original_tokens == 0:
            token_reduction = 0.0
        else:
            token_reduction = 100.0 * (1.0 - (self.cluster_tokens / self.original_tokens))

        return {
            "original_posts": self.original_posts,
            "clusters": self.clusters,
            "compression": round(compression_ratio, 2),
            "token_reduction_percentage": round(token_reduction, 2)
        }
