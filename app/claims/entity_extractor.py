import spacy
from typing import List
from app.claims.models import Entity
import uuid

class EntityExtractor:
    """
    Extracts named entities (PERSON, ORGANIZATION, LOCATION, EVENT, PRODUCT).
    """
    def __init__(self, model_name="en_core_web_sm"):
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            import subprocess
            import sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model_name], check=True)
            self.nlp = spacy.load(model_name)

    def extract(self, text: str) -> List[Entity]:
        doc = self.nlp(text)
        entities = []
        
        allowed_labels = {"PERSON", "ORG", "GPE", "LOC", "EVENT", "PRODUCT"}
        
        for ent in doc.ents:
            if ent.label_ in allowed_labels:
                entity_type = ent.label_
                if entity_type in ["GPE", "LOC"]:
                    entity_type = "LOCATION"
                elif entity_type == "ORG":
                    entity_type = "ORGANIZATION"
                    
                entities.append(Entity(
                    entity_id=f"ENT_{uuid.uuid4().hex[:8]}",
                    entity_name=ent.text,
                    entity_type=entity_type
                ))
                
        return entities
