from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Tweet(BaseModel):
    """Normalized tweet payload accepted by the ingestion layer."""

    id: str = Field(..., min_length=1)
    text: str
    created_at: datetime | None = None
    author_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow")


class TweetBatch(BaseModel):
    """Container for JSON files that wrap tweets in a top-level object."""

    tweets: list[Tweet] = Field(default_factory=list)
