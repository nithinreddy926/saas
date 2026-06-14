from typing import Protocol

class ClaimTrustInterface(Protocol):
    """
    Interface for the Phase 4 Claim Intelligence Layer 
    to securely consume trust scores without coupling implementations.
    """
    def get_source_trust(self, source_id: str) -> float:
        ...
