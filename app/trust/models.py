from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field

class SourceProfile(BaseModel):
    """
    Generic Trust Profile for a source.
    Trust is derived dynamically rather than statically stored.
    """
    source_id: str
    
    # Generic Signals (Platform Agnostic)
    historical_accuracy: float = Field(default=0.5, ge=0.0, le=1.0)
    source_authority: float = Field(default=0.5, ge=0.0, le=1.0)
    behavior_score: float = Field(default=1.0, ge=0.0, le=1.0)
    bot_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Track historical semantics for behavior engine
    topic_vector: Optional[list[float]] = None
    post_count: int = 0
    
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ClusterTrust(BaseModel):
    """
    Aggregated trust for a semantic cluster.
    """
    cluster_id: str
    cluster_trust_score: float = Field(ge=0.0, le=1.0)
    source_count: int = Field(ge=0)
