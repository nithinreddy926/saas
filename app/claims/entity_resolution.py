from typing import List
from app.claims.models import Entity

class EntityResolutionEngine:
    """
    Merges duplicate entities into canonical forms (e.g., NASA vs National Aeronautics and Space Administration).
    """
    def __init__(self):
        self._aliases = {
            "national aeronautics and space administration": "NASA",
            "spacex": "SpaceX",
            "space exploration technologies corp": "SpaceX"
        }
        
    def resolve(self, entities: List[Entity]) -> List[Entity]:
        resolved_entities = {}
        for ent in entities:
            lower_name = ent.entity_name.lower().strip()
            canonical_name = self._aliases.get(lower_name, ent.entity_name)
            
            # Simple merge by canonical name
            if canonical_name not in resolved_entities:
                ent.entity_name = canonical_name
                resolved_entities[canonical_name] = ent
                
        return list(resolved_entities.values())
