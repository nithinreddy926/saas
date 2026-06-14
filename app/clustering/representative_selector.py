from typing import Optional
from app.clustering.cluster_models import Cluster, ClusterMember
from app.scoring.information_density import InformationDensityScorer

class RepresentativeSelector:
    """
    Selects the best representative post for a given semantic cluster.
    Priorities:
    1. Highest Information Density
    2. Longest factual content
    3. Earliest timestamp
    """
    def __init__(self) -> None:
        self.scorer = InformationDensityScorer()

    def select_representative(self, cluster: Cluster) -> Optional[ClusterMember]:
        if not cluster.members:
            return None
            
        if len(cluster.members) == 1:
            return cluster.members[0]

        best_member: Optional[ClusterMember] = None
        best_score = -1.0
        best_length = -1
        best_time = None

        for member in cluster.members:
            score_result = self.scorer.score(member.text)
            density = score_result.score
            length = len(member.text)
            timestamp = member.timestamp

            is_better = False
            
            if best_member is None:
                is_better = True
            elif density > best_score:
                is_better = True
            elif density == best_score:
                if length > best_length:
                    is_better = True
                elif length == best_length:
                    if best_time is None or timestamp < best_time:
                        is_better = True

            if is_better:
                best_member = member
                best_score = density
                best_length = length
                best_time = timestamp

        return best_member

    def update_cluster(self, cluster: Cluster) -> None:
        """Updates the cluster's representative post in-place."""
        rep = self.select_representative(cluster)
        if rep:
            cluster.representative_post = rep
