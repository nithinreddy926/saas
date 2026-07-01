import spacy

class ClaimNormalizer:
    """
    Converts claims into canonical forms by lemmatizing and removing stop words.
    """
    def __init__(self, model_name="en_core_web_sm"):
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            import subprocess
            import sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model_name], check=True)
            self.nlp = spacy.load(model_name)

    def normalize(self, text: str) -> str:
        """
        e.g., "Launch postponed due to weather" -> "launch postpone weather"
        """
        doc = self.nlp(text.lower())
        tokens = []
        for token in doc:
            if not token.is_stop and not token.is_punct:
                tokens.append(token.lemma_)
        return " ".join(tokens)
