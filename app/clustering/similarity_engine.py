import numpy as np
from app.clustering.embedding_service import EmbeddingService

class SimilarityEngine:
    """
    Computes cosine similarities between semantic embeddings.
    """
    def __init__(self, default_threshold: float = 0.90) -> None:
        self.default_threshold = default_threshold
        self._embedding_service = EmbeddingService()

    def compute_similarity_texts(self, text_a: str, text_b: str) -> float:
        """
        Compute cosine similarity between two text strings.
        Returns a float between 0.0 and 1.0.
        """
        embeddings = self._embedding_service._sync_encode_missing([text_a, text_b])
        return self.compute_similarity_vectors(embeddings[0], embeddings[1])

    def compute_similarity_vectors(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """
        Compute cosine similarity between two 1D vectors.
        """
        dot_product = np.dot(vec_a, vec_b)
        norm_a = np.linalg.norm(vec_a)
        norm_b = np.linalg.norm(vec_b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
            
        similarity = float(dot_product / (norm_a * norm_b))
        # Ensure it stays within [0.0, 1.0] mathematically, handling slight float inaccuracies
        return max(0.0, min(1.0, similarity))

    def compute_batch_similarity(self, query_vec: np.ndarray, target_vecs: np.ndarray) -> np.ndarray:
        """
        Compute cosine similarities between a query vector and a matrix of target vectors.
        query_vec: shape (D,)
        target_vecs: shape (N, D)
        Returns: 1D array of shape (N,) with similarity scores.
        """
        if len(target_vecs) == 0:
            return np.array([])
            
        dot_products = np.dot(target_vecs, query_vec)
        norms_targets = np.linalg.norm(target_vecs, axis=1)
        norm_query = np.linalg.norm(query_vec)
        
        if norm_query == 0:
            return np.zeros(len(target_vecs))
            
        # Avoid division by zero
        norms_targets = np.where(norms_targets == 0, 1.0, norms_targets)
        
        similarities = dot_products / (norms_targets * norm_query)
        # Clip to [0.0, 1.0]
        return np.clip(similarities, 0.0, 1.0)
