import spacy
from typing import Dict, Optional

class ClaimExtractor:
    """
    Converts free-form text into structured (Subject, Predicate, Object) triplets.
    """
    def __init__(self, model_name="en_core_web_sm"):
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            import subprocess
            import sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model_name], check=True)
            self.nlp = spacy.load(model_name)

    def extract(self, text: str) -> Optional[Dict[str, str]]:
        doc = self.nlp(text)
        subject = None
        predicate = None
        obj = None

        # Basic dependency parsing heuristic
        for token in doc:
            if "subj" in token.dep_ and not subject:
                subject = token.text
            if token.pos_ == "VERB" and not predicate:
                predicate = token.lemma_
            if "obj" in token.dep_ and not obj:
                obj = token.text

        if subject and predicate:
            return {
                "subject": subject,
                "predicate": predicate,
                "object": obj if obj else ""
            }
        return None
