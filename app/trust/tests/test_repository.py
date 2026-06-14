import os
import pytest
from app.trust.models import SourceProfile
from app.trust.trust_events import TrustEvent
from app.trust.repository import InMemoryTrustRepository, SQLiteTrustRepository

@pytest.fixture
def memory_repo():
    return InMemoryTrustRepository()

@pytest.fixture
def sqlite_repo():
    db_path = "test_trust.db"
    repo = SQLiteTrustRepository(db_path=db_path)
    yield repo
    if os.path.exists(db_path):
        os.remove(db_path)

def test_memory_repo_update_and_get(memory_repo):
    profile = SourceProfile(source_id="123")
    memory_repo.update_profile(profile)
    
    fetched = memory_repo.get_profile("123")
    assert fetched is not None
    assert fetched.source_id == "123"

def test_memory_repo_trust_events(memory_repo):
    event = TrustEvent(source_id="123", previous_score=0.5, new_score=0.8, reason="test")
    memory_repo.record_trust_event(event)
    
    history = memory_repo.get_trust_history("123")
    assert len(history) == 1
    assert history[0].reason == "test"

def test_sqlite_repo_update_and_get(sqlite_repo):
    profile = SourceProfile(source_id="abc")
    sqlite_repo.update_profile(profile)
    
    fetched = sqlite_repo.get_profile("abc")
    assert fetched is not None
    assert fetched.source_id == "abc"
    assert fetched.behavior_score == 1.0

def test_sqlite_repo_trust_events(sqlite_repo):
    event1 = TrustEvent(source_id="abc", previous_score=0.5, new_score=0.6, reason="e1")
    event2 = TrustEvent(source_id="abc", previous_score=0.6, new_score=0.4, reason="e2")
    
    sqlite_repo.record_trust_event(event1)
    sqlite_repo.record_trust_event(event2)
    
    history = sqlite_repo.get_trust_history("abc")
    assert len(history) == 2
    assert history[0].reason == "e1"
    assert history[1].reason == "e2"
