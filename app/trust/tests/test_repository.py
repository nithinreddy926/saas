from app.trust.models import SourceProfile
from app.trust.repository import TrustRepository

def test_trust_repository_upsert_and_get():
    repo = TrustRepository()
    profile = SourceProfile(source_id="123")
    
    # Initially none
    assert repo.get_profile("123") is None
    
    # Upsert
    repo.upsert_profile(profile)
    fetched = repo.get_profile("123")
    assert fetched is not None
    assert fetched.source_id == "123"
    
    # Update
    profile.historical_accuracy = 0.9
    repo.upsert_profile(profile)
    assert repo.get_profile("123").historical_accuracy == 0.9

def test_trust_repository_bulk_upsert():
    repo = TrustRepository()
    profiles = [SourceProfile(source_id="A"), SourceProfile(source_id="B")]
    
    repo.bulk_upsert(profiles)
    
    assert repo.get_profile("A") is not None
    assert repo.get_profile("B") is not None
