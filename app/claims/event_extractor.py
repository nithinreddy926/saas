import spacy
from typing import Dict, Any, Optional

class EventExtractor:
    """
    Extracts Events including Type, Actors, Time, Location, and Cause.
    """
    def __init__(self, model_name="en_core_web_sm"):
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            import subprocess
            import sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model_name], check=True)
            self.nlp = spacy.load(model_name)

    def extract(self, text: str) -> Optional[Dict[str, Any]]:
        doc = self.nlp(text)
        
        event_type = None
        cause = None
        
        # Identify main verb as the event type
        for token in doc:
            if token.pos_ == "VERB" and not event_type:
                event_type = token.lemma_
                
            # Basic causal heuristic
            if token.lower_ in ["due", "because", "caused"]:
                cause = " ".join([t.text for t in doc[token.i:]]).strip()
                
        if not event_type:
            return None
            
        participants = [ent.text for ent in doc.ents if ent.label_ in ["ORG", "PERSON"]]
        location = next((ent.text for ent in doc.ents if ent.label_ in ["GPE", "LOC"]), None)
        
        # Temporal info extraction
        time_text = next((ent.text for ent in doc.ents if ent.label_ in ["DATE", "TIME"]), None)
        
        return {
            "event_type": event_type,
            "cause": cause,
            "participants": participants,
            "location": location,
            "time_text": time_text
        }
