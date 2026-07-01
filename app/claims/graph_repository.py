from typing import Protocol, List, Any
from app.claims.models import Entity, ClaimRelationship, ClaimDependency

class GraphRepository(Protocol):
    """
    Graph Abstraction Layer to allow migrating from NetworkX 
    to robust Graph databases like Neo4j, TigerGraph, or Memgraph in the future.
    """
    def add_entity_node(self, entity: Entity) -> None:
        ...

    def add_claim_node(self, claim_id: str, attributes: dict) -> None:
        ...

    def add_relationship(self, relationship: ClaimRelationship) -> None:
        ...

    def add_dependency(self, dependency: ClaimDependency) -> None:
        ...

    def get_connected_claims(self, claim_id: str, rel_type: str = None) -> List[str]:
        ...

    def get_dependencies(self, claim_id: str) -> List[ClaimDependency]:
        ...
