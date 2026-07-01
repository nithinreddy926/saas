from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class ClaimTriplet(BaseModel):
    subject: str
    predicate: str
    object: str
    confidence: float = 0.0
    extraction_rule: str = "dependency_parse"

class ClaimLineage(BaseModel):
    source_post_id: str
    cluster_id: Optional[str] = None
    phase2_cluster_id: Optional[str] = None
    source_text: str
    extractor_version: str

class ClaimLifecycle(BaseModel):
    state: str = "ACTIVE" # ACTIVE, ARCHIVED, EXPIRED, INVALIDATED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    invalidated_reason: Optional[str] = None

class EnterpriseClaim(BaseModel):
    claim_id: str
    tenant_id: str
    canonical_hash: str
    triplet: ClaimTriplet
    lineage: ClaimLineage
    lifecycle: ClaimLifecycle
    needs_human_review: bool = False
