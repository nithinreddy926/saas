from app.claims.graph_repository import GraphRepository
from app.claims.models import ClaimEvidence
import uuid

class EvidenceGraph:
    """
    Models the lineage: Claim -> Evidence -> Sources -> Clusters
    """
    def __init__(self, repo: GraphRepository):
        self.repo = repo
        
    def add_evidence(self, claim_id: str, source_id: str, confidence: float) -> ClaimEvidence:
        ev = ClaimEvidence(
            evidence_id=f"EV_{uuid.uuid4().hex[:8]}",
            claim_id=claim_id,
            source_id=source_id,
            confidence=confidence
        )
        # In a real implementation, this interacts heavily with the GraphRepository
        # to ensure fast traversal of Claim -> Source nodes.
        return ev
