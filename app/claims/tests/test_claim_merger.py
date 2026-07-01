from app.claims.claim_merger import ClaimMerger
from app.claims.models import Claim
from datetime import datetime, timezone

def test_claim_merger():
    merger = ClaimMerger()
    c1 = Claim(
        claim_id="1", claim_text="test", subject="S", predicate="P", object_str="O",
        supporting_sources=["A"], created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)
    )
    c2 = Claim(
        claim_id="2", claim_text="test2", subject="S", predicate="P", object_str="O",
        supporting_sources=["B"], created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)
    )
    
    merged = merger.merge([c1, c2])
    assert merged is not None
    assert set(merged.supporting_sources) == {"A", "B"}
    assert merged.claim_id == "1"
