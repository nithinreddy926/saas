from typing import Optional, Dict
from app.trust.models import SourceProfile

class TrustRepository:
    """
    Storage layer for SourceProfiles.
    Uses in-memory dictionary for Phase 3, designed to be swapped with PostgreSQL later.
    """
    def __init__(self) -> None:
        self._profiles: Dict[str, SourceProfile] = {}

    def get_profile(self, source_id: str) -> Optional[SourceProfile]:
        """Retrieve a SourceProfile by ID."""
        return self._profiles.get(source_id)

    def upsert_profile(self, profile: SourceProfile) -> None:
        """Insert or update a SourceProfile."""
        self._profiles[profile.source_id] = profile

    def bulk_upsert(self, profiles: list[SourceProfile]) -> None:
        """Insert or update multiple SourceProfiles efficiently."""
        for profile in profiles:
            self.upsert_profile(profile)
