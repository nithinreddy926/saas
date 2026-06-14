import json
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter, ValidationError

from app.ingestion.models import Tweet, TweetBatch

_tweet_list_adapter = TypeAdapter(list[Tweet])


def load_tweets_from_json(path: str | Path) -> list[Tweet]:
    """Load tweets from a JSON file.

    Supported formats:
    - A top-level array of tweet objects.
    - A top-level object with a ``tweets`` array.
    """

    json_path = Path(path)
    try:
        raw_payload: Any = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {json_path}") from exc

    try:
        if isinstance(raw_payload, list):
            return _tweet_list_adapter.validate_python(raw_payload)
        if isinstance(raw_payload, dict):
            return TweetBatch.model_validate(raw_payload).tweets
    except ValidationError as exc:
        raise ValueError(f"Invalid tweet payload in {json_path}") from exc

    raise ValueError("Tweet JSON must be an array or an object with a 'tweets' array")
