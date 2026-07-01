import asyncio
import uuid
import yaml
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from cachetools import TTLCache

from app.verification.models import (
    VerificationResult, EvidenceSnapshot, TruthAuditTrail, ContradictionEdge, 
    VerificationStatus, VerificationExplanation, VerificationMetrics
)
from app.verification.repository import SQLiteVerificationRepository
from app.verification.probability_engine import ProbabilityEngine, ConfidenceCalculator

logger = logging.getLogger(__name__)

def load_yaml_config() -> dict:
    try:
        with open("config/verification.yaml", "r") as f:
            return yaml.safe_load(f)
    except Exception:
        return {}

metrics = VerificationMetrics()

class TruthEngine:
    """
    Master Orchestrator for Phase 5: Truth Confidence Engine.
    Handles SingleFlight execution, cycle-detection, state management, and logging.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TruthEngine, cls).__new__(cls)
            cls._instance._init_engine()
        return cls._instance

    def _init_engine(self):
        self.config = load_yaml_config()
        self.versions = self.config.get("versions", {
            "verification_version": "v1", "formula_version": "v1", "explanation_version": "v1"
        })
        
        self.repository = SQLiteVerificationRepository()
        self.probability_engine = ProbabilityEngine()
        self.confidence_calculator = ConfidenceCalculator()
        
        self._cache = TTLCache(maxsize=100000, ttl=self.config.get("limits", {}).get("cache_ttl_seconds", 3600))
        self._futures = {}
        self._lock = asyncio.Lock()
        
    def _detect_cycle(self, claim_id: str, dependencies: List[str], visited: set) -> bool:
        if claim_id in visited:
            return True
        visited.add(claim_id)
        for dep in dependencies:
            # In a real impl, fetch the dep's dependencies.
            # Mock recursive check here
            if self._detect_cycle(dep, [], visited):
                return True
        visited.remove(claim_id)
        return False

    def _sync_verify_claim(self, claim_id: str, tenant_id: str, context: Dict[str, Any]) -> VerificationResult:
        # Dependency Cycle Detection
        deps = context.get("dependencies", [])
        if self._detect_cycle(claim_id, deps, set()):
            logger.warning(f"Circular dependency detected for claim {claim_id}. Short-circuiting verification.")
            dependency_score = 0.0
        else:
            dependency_score = context.get("dependency_score", 1.0)
            
        old_result = self.repository.get_verification(claim_id, tenant_id)
        old_probability = old_result.truth_probability if old_result else 0.0
        old_status = old_result.status if old_result else VerificationStatus.UNVERIFIED
        
        # Calculate scores
        evidence_score = context.get("evidence_score", 0.8)
        support_score = context.get("support_score", 0.7)
        source_trust_score = context.get("source_trust_score", 0.9)
        temporal_score = context.get("temporal_score", 1.0)
        contradiction_score = context.get("contradiction_score", 0.1)
        
        truth_prob, explanation_factors = self.probability_engine.compute_truth_probability(
            evidence_score, support_score, source_trust_score, dependency_score, temporal_score, contradiction_score
        )
        
        confidence = self.confidence_calculator.compute_confidence(
            evidence_count=context.get("evidence_count", 5),
            source_diversity_score=context.get("source_diversity_score", 0.8),
            trust_diversity=context.get("trust_diversity", 0.7),
            claim_age_hours=context.get("claim_age_hours", 48.0),
            contradiction_density=contradiction_score
        )
        
        # Determine Status
        if truth_prob > 0.8 and confidence > 0.7:
            new_status = VerificationStatus.LIKELY_TRUE
        elif truth_prob < 0.2 and confidence > 0.7:
            new_status = VerificationStatus.LIKELY_FALSE
        else:
            new_status = VerificationStatus.INCONCLUSIVE
            
        # Reversal Monitoring
        if old_status == VerificationStatus.LIKELY_TRUE and new_status == VerificationStatus.LIKELY_FALSE:
            metrics.verification_reversal_rate += 1
            logger.warning(f"Verification Reversal! Claim {claim_id} flipped from TRUE to FALSE.")
            
        snapshot_id = str(uuid.uuid4())
        
        result = VerificationResult(
            verification_id=str(uuid.uuid4()),
            claim_id=claim_id,
            tenant_id=tenant_id,
            truth_probability=truth_prob,
            confidence=confidence,
            status=new_status,
            support_score=support_score,
            contradiction_score=contradiction_score,
            evidence_score=evidence_score,
            dependency_score=dependency_score,
            temporal_score=temporal_score,
            source_diversity_score=context.get("source_diversity_score", 0.8),
            evidence_snapshot_id=snapshot_id,
            explanation=VerificationExplanation(
                explanation_version=self.versions["explanation_version"],
                factors=explanation_factors
            ),
            verification_version=self.versions["verification_version"],
            formula_version=self.versions["formula_version"]
        )
        
        self.repository.upsert_verification(result)
        
        # Save Snapshot
        snapshot = EvidenceSnapshot(
            snapshot_id=snapshot_id,
            claim_id=claim_id,
            tenant_id=tenant_id,
            supporting_evidence_ids=context.get("supporting_evidence_ids", []),
            contradicting_evidence_ids=context.get("contradicting_evidence_ids", []),
            source_diversity_score=context.get("source_diversity_score", 0.8)
        )
        self.repository.record_snapshot(snapshot)
        
        # Save Audit Trail
        if old_probability != truth_prob:
            audit = TruthAuditTrail(
                audit_id=str(uuid.uuid4()),
                claim_id=claim_id,
                tenant_id=tenant_id,
                old_probability=old_probability,
                new_probability=truth_prob,
                old_status=old_status,
                new_status=new_status,
                reason="Routine Verification Calculation"
            )
            self.repository.record_audit_trail(audit)
            
        return result

    async def verify_claims_batch(self, payload_list: List[Dict[str, Any]], tenant_id: str) -> List[Optional[VerificationResult]]:
        results = [None] * len(payload_list)
        waiters = []
        to_process = []
        indices = []
        
        for i, req in enumerate(payload_list):
            claim_id = req["claim_id"]
            cache_key = f"{tenant_id}:{claim_id}"
            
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
                tasks = [
                    asyncio.to_thread(self._sync_verify_claim, req["claim_id"], tenant_id, req.get("context", {}))
                    for req in to_process
                ]
                new_verifications = await asyncio.gather(*tasks)
                
                for (orig_idx, cache_key), ver in zip(indices, new_verifications):
                    results[orig_idx] = ver
                    async with self._lock:
                        if cache_key in self._futures:
                            self._futures[cache_key].set_result(ver)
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
