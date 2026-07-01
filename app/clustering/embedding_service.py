import logging
import hashlib
import asyncio
import time
from typing import Any
from cachetools import TTLCache
import yaml

logger = logging.getLogger(__name__)

def load_yaml_config() -> dict:
    try:
        with open("config/clustering.yaml", "r") as f:
            return yaml.safe_load(f)
    except Exception:
        return {"embedding": {"model_name": "all-MiniLM-L6-v2", "model_version": "v1"}}

class EmbeddingMetrics:
    def __init__(self):
        self.model_load_time_ms = 0.0
        self.model_ready = False
        self.cache_hits = 0
        self.cache_misses = 0

metrics = EmbeddingMetrics()

class EmbeddingService:
    """
    Singleton service for generating semantic embeddings.
    Offloads synchronous model.encode() to a background thread.
    Implements a SHA256 -> embedding cache to prevent re-processing duplicates.
    """
    _instance = None

    def __new__(cls, cache_size: int = 5000) -> "EmbeddingService":
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance._init_service(cache_size)
        return cls._instance

    def _init_service(self, cache_size: int) -> None:
        self._cache = TTLCache(maxsize=cache_size, ttl=86400)
        self._futures = {}
        self._model = None
        self._lock = asyncio.Lock()
        self.config = load_yaml_config()["embedding"]
        self.version = self.config["model_version"]

    def _load_model(self) -> None:
        if self._model is None:
            import psutil
            import os
            process = psutil.Process(os.getpid())
            rss_before = process.memory_info().rss / (1024 * 1024)
            logger.info(f"RSS Before Model Load: {rss_before:.1f} MB")
            
            t0 = time.perf_counter()
            logger.info(f"Loading sentence-transformers model '{self.config['model_name']}'")
            from sentence_transformers import SentenceTransformer
            import torch
            
            # Lockdown PyTorch C++ memory allocations
            torch.set_grad_enabled(False)
            torch.set_num_threads(4)
            torch.set_num_interop_threads(1)
            
            self._model = SentenceTransformer(self.config['model_name'])
            transformer_layer = self._model[0]
            transformer_layer.auto_model = torch.quantization.quantize_dynamic(
                transformer_layer.auto_model, {torch.nn.Linear}, dtype=torch.qint8
            )
            
            rss_after = process.memory_info().rss / (1024 * 1024)
            logger.info(f"RSS After Model Load: {rss_after:.1f} MB")
            
            metrics.model_load_time_ms = (time.perf_counter() - t0) * 1000
            metrics.model_ready = True
            
            # Trigger first inference right now to capture the actual peak C++ allocation footprint
            with torch.inference_mode():
                self._model.encode(["Warmup text to allocate C++ memory buffers"], batch_size=1, show_progress_bar=False)
            
            rss_first_inf = process.memory_info().rss / (1024 * 1024)
            logger.info(f"RSS After First Inference: {rss_first_inf:.1f} MB")

    def _sync_encode_missing(self, texts: list[str]) -> list[Any]:
        self._load_model()
        import torch
        with torch.inference_mode():
            return self._model.encode(texts, batch_size=256, show_progress_bar=False)

    async def encode(self, texts: list[str]) -> list[Any]:
        if not texts:
            return []

        results = [None] * len(texts)
        texts_to_encode = []
        indices_to_encode = []
        waiters = []

        for i, text in enumerate(texts):
            text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()
            cached_emb = self._cache.get(text_hash)
            if cached_emb is not None:
                metrics.cache_hits += 1
                results[i] = cached_emb
            else:
                async with self._lock:
                    if text_hash in self._futures:
                        waiters.append((i, self._futures[text_hash]))
                    else:
                        fut = asyncio.Future()
                        self._futures[text_hash] = fut
                        metrics.cache_misses += 1
                        texts_to_encode.append(text)
                        indices_to_encode.append((i, text_hash))

        # Perform computation for the leaders
        if texts_to_encode:
            try:
                new_embeddings = await asyncio.to_thread(self._sync_encode_missing, texts_to_encode)
                for (original_idx, text_hash), emb in zip(indices_to_encode, new_embeddings):
                    results[original_idx] = emb
                    self._cache[text_hash] = emb
                    # Resolve waiting futures
                    async with self._lock:
                        if text_hash in self._futures:
                            self._futures[text_hash].set_result(emb)
                            del self._futures[text_hash]
            except Exception as e:
                # Cleanup and propagate failure to prevent dead waiters
                for (_, text_hash) in indices_to_encode:
                    async with self._lock:
                        if text_hash in self._futures:
                            self._futures[text_hash].set_exception(e)
                            del self._futures[text_hash]
                raise e

        # Resolve waiters with a strict 30-second timeout
        for idx, fut in waiters:
            try:
                results[idx] = await asyncio.wait_for(asyncio.shield(fut), timeout=30.0)
            except asyncio.TimeoutError:
                logger.error("SingleFlight future timed out after 30s. Cleaning up orphan future.")
                # We can't identify the hash from the future easily without mapping, 
                # but the global GC or the original caller's exception block will handle `del`.
                results[idx] = None
            except Exception:
                results[idx] = None

        return results

    @classmethod
    def reset_instance(cls) -> None:
        cls._instance = None
