from app.claims.graph_repository import GraphRepository
from app.claims.models import ClaimRelationship

class ContradictionGraph:
    """
    Explicitly maps opposing claims, providing the core conflict map for Phase 5 Truth Verification.
    """
    def __init__(self, repo: GraphRepository):
        self.repo = repo
        
    def add_contradiction(self, claim_a_id: str, claim_b_id: str):
        rel = ClaimRelationship(
            source_claim=claim_a_id,
            target_claim=claim_b_id,
            relationship_type="CONTRADICTS"
        )
        self.repo.add_relationship(rel)
