import spacy
import asyncio
import hashlib
import time
import logging
from typing import Dict, Optional, List
from cachetools import TTLCache

logger = logging.getLogger(__name__)

class ClaimExtractionMetrics:
    def __init__(self):
        self.cache_hits = 0
        self.cache_misses = 0
        self.failed_parses = 0
        self.duplicate_claims = 0
        self.model_load_time_ms = 0.0

metrics = ClaimExtractionMetrics()

_GLOBAL_NLP = None

def _get_nlp(model_name: str):
    global _GLOBAL_NLP
    if _GLOBAL_NLP is None:
        try:
            _GLOBAL_NLP = spacy.load(model_name)
        except OSError:
            import subprocess, sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model_name], check=True)
            _GLOBAL_NLP = spacy.load(model_name)
    return _GLOBAL_NLP

def _sync_spacy_worker(texts: List[str], model_name: str) -> List[Optional[Dict[str, str]]]:
    nlp = _get_nlp(model_name)
    results = []
    try:
        for doc in nlp.pipe(texts, batch_size=256):
            try:
                subject, predicate, obj = None, None, None
                for token in doc:
                    if "subj" in token.dep_ and not subject:
                        subject = token.text
                    if token.pos_ == "VERB" and not predicate:
                        predicate = token.lemma_
                    if "obj" in token.dep_ and not obj:
                        obj = token.text
                if subject and predicate:
                    results.append({"subject": subject, "predicate": predicate, "object": obj or ""})
                else:
                    results.append(None)
            except Exception:
                results.append(None)
    except Exception:
        # Failsafe if the entire pipe crashes
        while len(results) < len(texts):
            results.append(None)
            
    # Ensure length matches exactly
    while len(results) < len(texts):
        results.append(None)
        
    return results

class ClaimExtractionService:
    """Enterprise Singleton for offloaded spaCy extraction with SHA256 TTLCaching"""
    _instance = None

    def __new__(cls, cache_size: int = 5000) -> "ClaimExtractionService":
        if cls._instance is None:
            cls._instance = super(ClaimExtractionService, cls).__new__(cls)
            cls._instance._init_service(cache_size)
        return cls._instance

    def _init_service(self, cache_size: int):
        self._cache = TTLCache(maxsize=cache_size, ttl=86400)
        self._futures = {}
        self._lock = asyncio.Lock()
        self.model_name = "en_core_web_sm"

    async def extract_batch(self, texts: List[str]) -> List[Optional[Dict[str, str]]]:
        if not texts:
            return []

        results = [None] * len(texts)
        texts_to_process = []
        indices = []
        waiters = []

        for i, text in enumerate(texts):
            thash = hashlib.sha256(text.encode('utf-8')).hexdigest()
            cached = self._cache.get(thash)
            if cached is not None:
                metrics.cache_hits += 1
                results[i] = cached
            else:
                async with self._lock:
                    if thash in self._futures:
                        waiters.append((i, self._futures[thash]))
                    else:
                        fut = asyncio.Future()
                        self._futures[thash] = fut
                        metrics.cache_misses += 1
                        texts_to_process.append(text)
                        indices.append((i, thash))

        if texts_to_process:
            try:
                new_extractions = await asyncio.to_thread(_sync_spacy_worker, texts_to_process, self.model_name)
                for (orig_idx, thash), ext in zip(indices, new_extractions):
                    results[orig_idx] = ext
                    if ext:
                        self._cache[thash] = ext
                    else:
                        metrics.failed_parses += 1
                    async with self._lock:
                        if thash in self._futures:
                            self._futures[thash].set_result(ext)
                            del self._futures[thash]
            except Exception as e:
                for (_, thash) in indices:
                    async with self._lock:
                        if thash in self._futures:
                            self._futures[thash].set_exception(e)
                            del self._futures[thash]
                raise e
                    
        for idx, fut in waiters:
            try:
                results[idx] = await asyncio.wait_for(asyncio.shield(fut), timeout=30.0)
            except asyncio.TimeoutError:
                logger.error("SingleFlight timeout in claim extraction")
                results[idx] = None
            except Exception:
                results[idx] = None
                
        return results
