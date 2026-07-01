from datetime import datetime, timezone
from app.claims.models import ClaimState

class ClaimStateManager:
    """
    State machine for Claims. 
    States: NEW, ACTIVE, UPDATED, SUPERSEDED, RESOLVED, RETRACTED
    """
    def __init__(self):
        self._states = {}
        
    def transition(self, claim_id: str, new_state: str) -> ClaimState:
        state = ClaimState(claim_id=claim_id, state=new_state, updated_at=datetime.now(timezone.utc))
        self._states[claim_id] = state
        return state
        
    def get_state(self, claim_id: str) -> str:
        s = self._states.get(claim_id)
        return s.state if s else "NEW"
