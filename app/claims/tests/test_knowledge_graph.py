from app.claims.knowledge_graph import KnowledgeGraph
from app.claims.models import ClaimRelationship, ClaimDependency

def test_knowledge_graph_relationship():
    kg = KnowledgeGraph()
    rel = ClaimRelationship(source_claim="C1", target_claim="C2", relationship_type="CONTRADICTS")
    kg.add_relationship(rel)
    connected = kg.get_connected_claims("C1", rel_type="CONTRADICTS")
    assert "C2" in connected

def test_knowledge_graph_dependency():
    kg = KnowledgeGraph()
    dep = ClaimDependency(parent_claim_id="P1", child_claim_id="C1", dependency_type="DERIVED_FROM")
    kg.add_dependency(dep)
    deps = kg.get_dependencies("C1")
    assert len(deps) == 1
    assert deps[0].parent_claim_id == "P1"
