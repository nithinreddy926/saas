from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class TrustExplanation(BaseModel):
    historical_accuracy_score: float
    source_authority_score: float
    behavior_score: float
    bot_penalty: float
    final_trust_score: float
    factors: List[str] = Field(default_factory=list)

class TrustEvent(BaseModel):
    trust_event_id: str
    source_id: str
    tenant_id: str
    old_score: float
    new_score: float
    old_state: str
    new_state: str
    reason: str
    factors: List[str]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    profile_version: str
    behavior_model_version: str
    trust_model_version: str

class SourceProfile(BaseModel):
    source_id: str
    tenant_id: str
    
    state: str = "ACTIVE" # ACTIVE, SUSPICIOUS, REVIEW_REQUIRED, RESTRICTED, BANNED
    
    historical_accuracy: float = Field(default=0.5, ge=0.0, le=1.0)
    source_authority: float = Field(default=0.5, ge=0.0, le=1.0)
    behavior_score: float = Field(default=1.0, ge=0.0, le=1.0)
    bot_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    trust_score: float = Field(default=0.5, ge=0.0, le=1.0)
    topic_vector: Optional[List[float]] = None
    
    total_posts_seen: int = 0
    trusted_claims: int = 0
    false_claims: int = 0
    evidence_count: int = 0
    
    supporting_evidence_count: int = 0
    contradicting_evidence_count: int = 0
    
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    profile_version: str = "v1"

class ReputationEdge(BaseModel):
    source_a: str
    source_b: str
    tenant_id: str
    weight: float = Field(default=1.0, ge=0.0, le=10.0)
    interaction_type: str # SHARED_CLUSTER, TEMPORAL_SYNC
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
