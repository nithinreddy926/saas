from datetime import datetime, timezone
from typing import List, Optional, Any
from pydantic import BaseModel, Field

class ClusterMember(BaseModel):
    """A post that belongs to a cluster."""
    post_id: str
    text: str
    similarity_to_representative: float = Field(ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)

class Cluster(BaseModel):
    """A semantic cluster of posts."""
    cluster_id: str
    representative_post: Optional[ClusterMember] = None
    members: List[ClusterMember] = Field(default_factory=list)
    cluster_size: int = 0
    average_similarity: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def add_member(self, member: ClusterMember) -> None:
        """Add a member and update running averages."""
        self.members.append(member)
        self.cluster_size = len(self.members)
        
        # Recalculate average similarity
        total_sim = sum(m.similarity_to_representative for m in self.members)
        self.average_similarity = total_sim / self.cluster_size

class ClusterResult(BaseModel):
    """The result of a clustering operation for an incoming post."""
    post_id: str
    cluster_id: str
    is_new_cluster: bool
    similarity_score: float
    cluster_size_after: int
    
    # Embedding Lifecycle Payload (Zero-Copy)
    embedding: Optional[Any] = None
    embedding_version: str = ""
    embedding_dimension: int = 0
    embedding_source: str = ""
