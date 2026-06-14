from datetime import datetime, timezone
from pydantic import BaseModel, Field

class TrustEvent(BaseModel):
    """
    An auditable event explaining why a source's trust score or signals changed.
    """
    source_id: str
    previous_score: float = Field(ge=0.0, le=1.0)
    new_score: float = Field(ge=0.0, le=1.0)
    reason: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
