from app.trust.models import ClusterTrust
from app.trust.scoring_engine import ScoringEngine
from app.trust.repository import TrustRepository

class ClusterTrustAggregator:
    """
    Computes the aggregated trust of a semantic cluster by averaging 
    the derived trust_score and summing evidence counts of all contributing sources.
    """
    def __init__(self, repository: TrustRepository) -> None:
        self.repository = repository
        self.scoring_engine = ScoringEngine()

    def aggregate(self, cluster_id: str, source_ids: list[str]) -> ClusterTrust:
        """
        Calculates the cluster trust score and aggregates quantity of evidence.
        """
        if not source_ids:
            return ClusterTrust(
                cluster_id=cluster_id, 
                cluster_trust_score=0.0, 
                source_count=0,
                evidence_count=0,
                average_source_trust=0.0
            )
            
        total_trust = 0.0
        total_evidence = 0
        valid_sources = 0
        
        for sid in source_ids:
            profile = self.repository.get_profile(sid)
            if profile:
                payload = self.scoring_engine.calculate_score(profile)
                total_trust += payload["trust_score"]
                total_evidence += profile.evidence_count
                valid_sources += 1
                
        if valid_sources == 0:
            return ClusterTrust(
                cluster_id=cluster_id, 
                cluster_trust_score=0.0, 
                source_count=0,
                evidence_count=0,
                average_source_trust=0.0
            )
            
        avg_trust = total_trust / valid_sources
        
        return ClusterTrust(
            cluster_id=cluster_id,
            cluster_trust_score=avg_trust,
            source_count=valid_sources,
            evidence_count=total_evidence,
            average_source_trust=avg_trust
        )
