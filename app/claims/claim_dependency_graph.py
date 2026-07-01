from app.claims.graph_repository import GraphRepository
from app.claims.models import ClaimDependency

class ClaimDependencyGraph:
    """
    Maps causal chains (e.g. Launch delayed DEPENDS_ON Weather severe).
    """
    def __init__(self, repo: GraphRepository):
        self.repo = repo
        
    def add_dependency(self, parent_id: str, child_id: str, dep_type: str) -> ClaimDependency:
        dep = ClaimDependency(
            parent_claim_id=parent_id,
            child_claim_id=child_id,
            dependency_type=dep_type
        )
        self.repo.add_dependency(dep)
        return dep
