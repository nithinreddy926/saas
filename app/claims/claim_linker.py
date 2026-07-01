from app.claims.graph_repository import GraphRepository
from app.claims.models import ClaimRelationship

class ClaimLinker:
    """
    Networks related distinct claims together (e.g. Launch delayed -> Weather severe).
    """
    def __init__(self, repo: GraphRepository):
        self.repo = repo
        
    def link_claims(self, claim_a_id: str, claim_b_id: str):
        rel = ClaimRelationship(
            source_claim=claim_a_id,
            target_claim=claim_b_id,
            relationship_type="REFERENCES"
        )
        self.repo.add_relationship(rel)
