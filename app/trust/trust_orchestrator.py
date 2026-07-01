import asyncio
import hashlib
import uuid
import yaml
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from cachetools import TTLCache

from app.trust.models import SourceProfile, TrustEvent, TrustExplanation, ReputationEdge
from app.trust.repository import SQLiteTrustRepository
from app.trust.behavior_engine import BehaviorEngine
from app.trust.bot_detector import BotDetector
from app.trust.scoring_engine import ScoringEngine
from app.clustering.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

def load_yaml_config() -> dict:
    try:
        with open("config/trust.yaml", "r") as f:
            return yaml.safe_load(f)
    except Exception:
        return {"models": {"profile_version": "v1", "behavior_model_version": "v1", "trust_model_version": "v1"}}

class TrustMetrics:
    def __init__(self):
        self.bot_detection_rate = 0.0
        self.sybil_detection_rate = 0.0
        self.false_positive_rate = 0.0
        self.trust_drift_alerts = 0
        self.average_graph_degree = 0.0
        self.isolated_profile_rate = 0.0
        self.cache_hits = 0
        self.cache_misses = 0

metrics = TrustMetrics()

class TrustOrchestrator:
    """
    Enterprise Async SingleFlight Orchestrator for Phase 4.
    """
    _instance = None

    def __new__(cls, cache_size: int = 5000):
        if cls._instance is None:
            cls._instance = super(TrustOrchestrator, cls).__new__(cls)
            cls._instance._init_orchestrator(cache_size)
        return cls._instance

    def _init_orchestrator(self, cache_size: int):
        self.repository = SQLiteTrustRepository()
        self.behavior_engine = BehaviorEngine()
        self.bot_detector = BotDetector()
        self.scoring_engine = ScoringEngine()
        self.embedding_service = EmbeddingService()
        
        self.config = load_yaml_config()
        self.versions = self.config.get("models", {})
        
        self._cache = TTLCache(maxsize=cache_size, ttl=300) # Fast RAM Cache for profiles
        self._futures = {}
        self._lock = asyncio.Lock()

    def _sync_worker(self, source_id: str, tenant_id: str, text: str, context: Dict[str, Any], text_embedding: Any = None) -> tuple:
        # Load from DB
        profile = self.repository.get_profile(source_id, tenant_id)
        if not profile:
            profile = SourceProfile(source_id=source_id, tenant_id=tenant_id, profile_version=self.versions.get("profile_version", "v1"))
            
        old_score = profile.trust_score
        old_state = profile.state
        
        # Analyze
        self.behavior_engine.analyze(profile, text, context, text_embedding)
        self.bot_detector.analyze(profile, context)
        
        # Explainability Scoring
        final_score = (profile.historical_accuracy + profile.behavior_score) / 2.0 - profile.bot_probability
        final_score = max(0.0, min(1.0, final_score))
        profile.trust_score = final_score
        profile.total_posts_seen += 1
        profile.last_updated = datetime.now(timezone.utc)
        
        factors = []
        if profile.bot_probability > 0.5: factors.append("bot_behavior")
        if profile.behavior_score < 0.5: factors.append("toxic_behavior")
        if len(factors) == 0: factors.append("neutral_behavior")
        
        # State transitions
        if final_score >= 0.8: new_state = "ACTIVE"
        elif 0.4 <= final_score < 0.8: new_state = "REVIEW_REQUIRED"
        elif 0.2 <= final_score < 0.4: new_state = "SUSPICIOUS"
        else: new_state = "RESTRICTED"
        
        profile.state = new_state
        
        # Drift Monitoring
        if abs(old_score - final_score) >= 0.5:
            metrics.trust_drift_alerts += 1
            logger.warning(f"Trust Drift Alert! {source_id} plummeted from {old_score} to {final_score}")
            
        # Audit Trail
        event = None
        if old_state != new_state or profile.total_posts_seen == 1:
            event = TrustEvent(
                trust_event_id=str(uuid.uuid4()),
                source_id=source_id,
                tenant_id=tenant_id,
                old_score=old_score,
                new_score=final_score,
                old_state=old_state,
                new_state=new_state,
                reason="State change triggered by scoring pipeline",
                factors=factors,
                profile_version=self.versions.get("profile_version", "v1"),
                behavior_model_version=self.versions.get("behavior_model_version", "v1"),
                trust_model_version=self.versions.get("trust_model_version", "v1")
            )
            
        # Coordinated Botnet Detection via Reputation Graph
        edges = []
        if context.get("cluster_id"):
            for other_source in context.get("related_sources", []):
                if other_source != source_id:
                    edge = ReputationEdge(
                        source_a=source_id,
                        source_b=other_source,
                        tenant_id=tenant_id,
                        weight=1.5,
                        interaction_type="SHARED_CLUSTER"
                    )
                    edges.append(edge)
            
        return profile, event, edges

    async def process_batch(self, payload_list: List[Dict[str, Any]], tenant_id: str) -> List[Optional[SourceProfile]]:
        results = [None] * len(payload_list)
        waiters = []
        to_process = []
        indices = []
        
        for i, req in enumerate(payload_list):
            source_id = req["source_id"]
            cache_key = f"{tenant_id}:{source_id}"
            
            cached_profile = self._cache.get(cache_key)
            if cached_profile:
                metrics.cache_hits += 1
                results[i] = cached_profile
                continue
                
            metrics.cache_misses += 1
            async with self._lock:
                if cache_key in self._futures:
                    waiters.append((i, self._futures[cache_key]))
                else:
                    fut = asyncio.Future()
                    self._futures[cache_key] = fut
                    to_process.append(req)
                    indices.append((i, cache_key))
                    
        if to_process:
            try:
                # Embedding Lifecycle Validation & Reuse
                batch_embeddings = []
                missing_texts = []
                missing_indices = []
                
                for idx, req in enumerate(to_process):
                    emb = req.get("context", {}).get("text_embedding")
                    emb_version = req.get("context", {}).get("embedding_version", "")
                    emb_dim = req.get("context", {}).get("embedding_dimension", 0)
                    
                    if emb is not None and emb_version == self.embedding_service.version and emb_dim == 384:
                        batch_embeddings.append(emb)
                    else:
                        if emb is not None:
                            logger.warning(f"embedding_version_mismatch: found v='{emb_version}' dim={emb_dim}, expected v='{self.embedding_service.version}' dim=384. Regenerating...")
                        batch_embeddings.append(None)
                        missing_texts.append(req["text"])
                        missing_indices.append(idx)
                        
                if missing_texts:
                    new_embs = await self.embedding_service.encode(missing_texts)
                    for idx, new_emb in zip(missing_indices, new_embs):
                        batch_embeddings[idx] = new_emb
                
                # ThreadPool executing Heavy Sync Operations (Scoring + Behavior Models)
                tasks = [
                    asyncio.to_thread(self._sync_worker, req["source_id"], tenant_id, req["text"], req.get("context", {}), emb)
                    for req, emb in zip(to_process, batch_embeddings)
                ]
                worker_results = await asyncio.gather(*tasks)
                
                # Bulk Writes
                all_profiles = []
                all_events = []
                all_edges = []
                for (profile, event, edges) in worker_results:
                    all_profiles.append(profile)
                    if event: all_events.append(event)
                    if edges: all_edges.extend(edges)
                    
                # Offload DB bulk writes
                await asyncio.to_thread(self.repository.update_profiles, all_profiles)
                if all_events:
                    await asyncio.to_thread(self.repository.record_trust_events, all_events)
                if all_edges:
                    await asyncio.to_thread(self.repository.upsert_reputation_edges, all_edges)
                
                for (orig_idx, cache_key), (profile, _, _) in zip(indices, worker_results):
                    results[orig_idx] = profile
                    if profile:
                        self._cache[cache_key] = profile
                    async with self._lock:
                        if cache_key in self._futures:
                            self._futures[cache_key].set_result(profile)
                            del self._futures[cache_key]
                            
            except Exception as e:
                for (_, cache_key) in indices:
                    async with self._lock:
                        if cache_key in self._futures:
                            self._futures[cache_key].set_exception(e)
                            del self._futures[cache_key]
                raise e

        # Resolve waiters
        for idx, fut in waiters:
            try:
                results[idx] = await asyncio.wait_for(asyncio.shield(fut), timeout=30.0)
            except asyncio.TimeoutError:
                results[idx] = None
            except Exception:
                results[idx] = None
                
        return results
