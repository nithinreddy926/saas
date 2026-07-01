from typing import Protocol
from app.verification.models import VerificationResult

class VerificationInterface(Protocol):
    """
    Protocol for engines that determine the truth probability of a claim.
    """
    def verify_claim(self, claim_id: str) -> VerificationResult:
        ...
