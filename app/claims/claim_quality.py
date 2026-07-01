from app.claims.models import Claim, ClaimQuality

class ClaimQualityEngine:
    """
    Scores a claim based on completeness, temporal information, source diversity, and evidence density.
    """
    def assess(self, claim: Claim) -> ClaimQuality:
        # Completeness: has subject, predicate, object, location, time?
        fields = [claim.subject, claim.predicate, claim.object_str, claim.location, claim.timestamp]
        fields_present = sum(1 for x in fields if x)
        completeness = fields_present / 5.0
        
        # Evidence score: based on number of supporting sources
        evidence_score = min(1.0, len(claim.supporting_sources) / 10.0)
        
        # Diversity: idealized check for unique domains/networks. Simplistic calculation here.
        diversity = min(1.0, len(set(claim.supporting_sources)) / 5.0)
        
        quality = (completeness * 0.4) + (evidence_score * 0.4) + (diversity * 0.2)
        
        return ClaimQuality(
            claim_id=claim.claim_id,
            quality_score=quality,
            completeness_score=completeness,
            evidence_score=evidence_score,
            evidence_diversity_score=diversity
        )
