import json

import pytest

from app.ingestion.loader import load_tweets_from_json


def test_load_tweets_from_top_level_array(tmp_path):
    payload = [
        {"id": "1", "text": "First tweet", "author_id": "alice"},
        {"id": "2", "text": "Second tweet", "metadata": {"source": "fixture"}},
    ]
    path = tmp_path / "tweets.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    tweets = load_tweets_from_json(path)

    assert [tweet.id for tweet in tweets] == ["1", "2"]
    assert tweets[0].author_id == "alice"
    assert tweets[1].metadata == {"source": "fixture"}


def test_load_tweets_from_wrapped_payload(tmp_path):
    path = tmp_path / "tweets.json"
    path.write_text(json.dumps({"tweets": [{"id": "1", "text": "Wrapped"}]}), encoding="utf-8")

    tweets = load_tweets_from_json(path)

    assert len(tweets) == 1
    assert tweets[0].text == "Wrapped"


def test_load_tweets_rejects_invalid_shape(tmp_path):
    path = tmp_path / "tweets.json"
    path.write_text(json.dumps({"items": []}), encoding="utf-8")

    with pytest.raises(ValueError, match="tweets"):
        load_tweets_from_json(path)
