import networkx as nx
from typing import List
from app.claims.models import Entity, ClaimRelationship, ClaimDependency

class KnowledgeGraph:
    """
    Implements GraphRepository using NetworkX (in-memory) for now.
    """
    def __init__(self):
        self.graph = nx.MultiDiGraph()
        
    def add_entity_node(self, entity: Entity) -> None:
        self.graph.add_node(entity.entity_id, type="Entity", name=entity.entity_name, entity_type=entity.entity_type)

    def add_claim_node(self, claim_id: str, attributes: dict) -> None:
        self.graph.add_node(claim_id, type="Claim", **attributes)

    def add_relationship(self, relationship: ClaimRelationship) -> None:
        self.graph.add_edge(
            relationship.source_claim, 
            relationship.target_claim, 
            key=relationship.relationship_type, 
            type=relationship.relationship_type
        )

    def add_dependency(self, dependency: ClaimDependency) -> None:
        self.graph.add_edge(
            dependency.parent_claim_id, 
            dependency.child_claim_id, 
            key=dependency.dependency_type, 
            type=dependency.dependency_type
        )

    def get_connected_claims(self, claim_id: str, rel_type: str = None) -> List[str]:
        if claim_id not in self.graph:
            return []
        connected = []
        for u, v, k, d in self.graph.out_edges(claim_id, keys=True, data=True):
            if rel_type is None or d.get("type") == rel_type:
                connected.append(v)
        return connected

    def get_dependencies(self, claim_id: str) -> List[ClaimDependency]:
        deps = []
        if claim_id not in self.graph:
            return deps
        for u, v, k, d in self.graph.in_edges(claim_id, keys=True, data=True):
            if d.get("type") in ["CAUSES", "DEPENDS_ON", "DERIVED_FROM", "REQUIRES"]:
                deps.append(ClaimDependency(
                    parent_claim_id=u,
                    child_claim_id=v,
                    dependency_type=d["type"]
                ))
        return deps
