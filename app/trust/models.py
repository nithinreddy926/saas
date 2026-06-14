from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field

class SourceProfile(BaseModel):
    """
    Source Profile Model tracking historical and behavioral signals.
    """
    source_id: str
    
    historical_accuracy: float = Field(default=0.5, ge=0.0, le=1.0)
    source_authority: float = Field(default=0.5, ge=0.0, le=1.0)
    behavior_score: float = Field(default=1.0, ge=0.0, le=1.0)
    bot_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    
    total_posts_seen: int = 0
    trusted_claims: int = 0
    false_claims: int = 0
    evidence_count: int = 0
    
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Internal tracking for behavioral engine embedding drifts
    topic_vector: Optional[list[float]] = None


class ClusterTrust(BaseModel):
    """
    Aggregated trust metrics for a given semantic cluster.
    """
    cluster_id: str
    cluster_trust_score: float = Field(ge=0.0, le=1.0)
    source_count: int = Field(ge=0)
    evidence_count: int = Field(ge=0)
    average_source_trust: float = Field(ge=0.0, le=1.0)
