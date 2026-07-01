import pytest
from app.claims.claim_extractor import ClaimExtractor

@pytest.fixture(scope="module")
def extractor():
    # Spacy models might be slow to load, fixture limits it to once per module
    return ClaimExtractor("en_core_web_sm")

def test_extract_basic(extractor):
    result = extractor.extract("SpaceX delayed the launch.")
    assert result is not None
    assert result["subject"].lower() == "spacex"
    assert "delay" in result["predicate"].lower()
