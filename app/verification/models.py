from enum import StrEnum
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class VerificationStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"
    UNDER_REVIEW = "UNDER_REVIEW"
    LIKELY_TRUE = "LIKELY_TRUE"
    LIKELY_FALSE = "LIKELY_FALSE"
    INCONCLUSIVE = "INCONCLUSIVE"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"

class EvidenceSnapshot(BaseModel):
    snapshot_id: str
    claim_id: str
    tenant_id: str
    supporting_evidence_ids: List[str]
    contradicting_evidence_ids: List[str]
    source_diversity_score: float = Field(ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TruthAuditTrail(BaseModel):
    audit_id: str
    claim_id: str
    tenant_id: str
    old_probability: float
    new_probability: float
    old_status: str
    new_status: str
    reason: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ContradictionEdge(BaseModel):
    claim_a: str
    claim_b: str
    tenant_id: str
    contradiction_strength: float = Field(ge=0.0, le=1.0)
    contradiction_type: str  # TEMPORAL, SEMANTIC, SOURCE_CONFLICT
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class VerificationExplanation(BaseModel):
    explanation_version: str
    factors: List[str]

class VerificationResult(BaseModel):
    verification_id: str
    claim_id: str
    tenant_id: str
    
    truth_probability: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    status: VerificationStatus = VerificationStatus.UNVERIFIED
    
    support_score: float = Field(ge=0.0, le=1.0)
    contradiction_score: float = Field(ge=0.0, le=1.0)
    evidence_score: float = Field(ge=0.0, le=1.0)
    dependency_score: float = Field(default=1.0, ge=0.0, le=1.0)
    temporal_score: float = Field(default=1.0, ge=0.0, le=1.0)
    source_diversity_score: float = Field(default=0.0, ge=0.0, le=1.0)
    
    evidence_snapshot_id: str
    explanation: VerificationExplanation
    
    verification_version: str
    formula_version: str
    
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class VerificationMetrics(BaseModel):
    verified_claims: int = 0
    likely_true: int = 0
    likely_false: int = 0
    inconclusive: int = 0
    average_truth_probability: float = 0.0
    average_confidence: float = 0.0
    evidence_graph_size: int = 0
    contradiction_count: int = 0
    verification_reversal_rate: float = 0.0
    calibration_error: float = 0.0
