import spacy
from typing import List, Dict

class RelationshipExtractor:
    """
    Extracts the Subject-Predicate-Object graph from free text.
    """
    def __init__(self, model_name="en_core_web_sm"):
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            import subprocess
            import sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model_name], check=True)
            self.nlp = spacy.load(model_name)

    def extract(self, text: str) -> List[Dict[str, str]]:
        doc = self.nlp(text)
        relationships = []
        
        for token in doc:
            if token.pos_ == "VERB":
                subj = None
                obj = None
                for child in token.children:
                    if "subj" in child.dep_:
                        subj = child.text
                    if "obj" in child.dep_:
                        obj = child.text
                if subj and obj:
                    relationships.append({
                        "subject": subj,
                        "predicate": token.lemma_,
                        "object": obj
                    })
        return relationships
