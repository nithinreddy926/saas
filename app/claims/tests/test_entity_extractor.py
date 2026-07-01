import pytest
from app.claims.entity_extractor import EntityExtractor

@pytest.fixture(scope="module")
def extractor():
    return EntityExtractor("en_core_web_sm")

def test_extract_entity(extractor):
    result = extractor.extract("NASA delayed Artemis launch.")
    assert len(result) > 0
    names = [e.entity_name for e in result]
    assert "NASA" in names
