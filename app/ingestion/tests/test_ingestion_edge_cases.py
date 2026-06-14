import json

import pytest
from pydantic import ValidationError

from app.ingestion.loader import load_tweets_from_json
from app.ingestion.models import Tweet
from app.ingestion.streamer import IngestionStreamConfig


def test_tweet_requires_non_empty_id():
    with pytest.raises(ValidationError):
        Tweet(id="", text="Missing stable identifier")


def test_tweet_parses_created_at_datetime():
    tweet = Tweet(id="1", text="Timestamped", created_at="2026-06-14T10:30:00Z")

    assert tweet.created_at is not None
    assert tweet.created_at.year == 2026


def test_tweet_preserves_unknown_provider_fields():
    tweet = Tweet(id="1", text="Provider field", conversation_id="abc-123")

    assert tweet.model_extra == {"conversation_id": "abc-123"}


def test_load_tweets_rejects_malformed_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        load_tweets_from_json(path)


def test_load_tweets_rejects_invalid_tweet_schema(tmp_path):
    path = tmp_path / "tweets.json"
    path.write_text(json.dumps([{"id": "1"}]), encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid tweet payload"):
        load_tweets_from_json(path)


def test_load_tweets_missing_file_surfaces_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_tweets_from_json(tmp_path / "missing.json")


@pytest.mark.parametrize(
    ("interval_seconds", "replay_speed_multiplier"),
    [
        (-0.1, 1.0),
        (1.0, 0.0),
        (1.0, -2.0),
    ],
)
def test_stream_config_rejects_invalid_timing(interval_seconds, replay_speed_multiplier):
    with pytest.raises(ValidationError):
        IngestionStreamConfig(
            interval_seconds=interval_seconds,
            replay_speed_multiplier=replay_speed_multiplier,
        )
