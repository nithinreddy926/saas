import logging
from collections import OrderedDict
from typing import Any

logger = logging.getLogger(__name__)

class EmbeddingService:
    """
    Singleton service for generating semantic embeddings using sentence-transformers.
    """
    _instance = None

    def __new__(cls, cache_size: int = 10000) -> "EmbeddingService":
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance._init_service(cache_size)
        return cls._instance

    def _init_service(self, cache_size: int) -> None:
        self._cache_size = cache_size
        self._cache: OrderedDict[str, Any] = OrderedDict()
        self._model = None

    def _load_model(self) -> None:
        """Lazily load the sentence-transformers model."""
        if self._model is None:
            logger.info("Loading sentence-transformers model 'all-MiniLM-L6-v2'")
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer("all-MiniLM-L6-v2")

    def encode(self, texts: list[str]) -> list[Any]:
        """
        Generate embeddings for a batch of texts.
        Uses an LRU cache to avoid re-encoding identical texts.
        """
        if not texts:
            return []

        # Ensure model is loaded
        self._load_model()

        results: list[Any] = [None] * len(texts)
        texts_to_encode: list[str] = []
        indices_to_encode: list[int] = []

        # Check cache
        for i, text in enumerate(texts):
            if text in self._cache:
                self._cache.move_to_end(text)
                results[i] = self._cache[text]
            else:
                texts_to_encode.append(text)
                indices_to_encode.append(i)

        # Encode missing
        if texts_to_encode:
            logger.debug(f"Encoding batch of {len(texts_to_encode)} texts")
            # SentenceTransformer encode returns a list of tensors or ndarrays
            embeddings = self._model.encode(texts_to_encode, show_progress_bar=False)

            for i, text, emb in zip(indices_to_encode, texts_to_encode, embeddings):
                results[i] = emb
                self._cache[text] = emb
                # Evict oldest if cache is full
                if len(self._cache) > self._cache_size:
                    self._cache.popitem(last=False)

        return results

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance (useful for testing)."""
        cls._instance = None
