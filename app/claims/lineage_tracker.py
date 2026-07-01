from app.claims.graph_repository import GraphRepository
from app.claims.models import ClaimDependency

class LineageTracker:
    """
    Maintains Claim Provenance (Original Claim -> Derived Claim).
    """
    def __init__(self, repo: GraphRepository):
        self.repo = repo
        
    def record_derivation(self, original_id: str, derived_id: str):
        dep = ClaimDependency(
            parent_claim_id=original_id,
            child_claim_id=derived_id,
            dependency_type="DERIVED_FROM"
        )
        self.repo.add_dependency(dep)
        
    def get_lineage(self, claim_id: str):
        return self.repo.get_dependencies(claim_id)
