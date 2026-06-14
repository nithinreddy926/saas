import asyncio
import json

import pytest

from app.ingestion.loader import load_tweets_from_json
from app.ingestion.streamer import IngestionStreamConfig, TweetStreamer

POST_COUNT = 10_000


def _post(index: int) -> dict[str, object]:
    return {
        "id": str(index),
        "text": f"Post {index} from SSTL on 2026-06-14",
        "author_id": f"user-{index % 100}",
        "metadata": {"partition": index % 10},
    }


@pytest.mark.load
def test_load_10000_posts_from_json_array(tmp_path):
    path = tmp_path / "tweets.json"
    path.write_text(json.dumps([_post(index) for index in range(POST_COUNT)]), encoding="utf-8")

    tweets = load_tweets_from_json(path)

    assert len(tweets) == POST_COUNT
    assert tweets[0].id == "0"
    assert tweets[-1].id == str(POST_COUNT - 1)
    assert tweets[-1].metadata == {"partition": 9}


@pytest.mark.load
def test_load_10000_posts_from_wrapped_json_payload(tmp_path):
    path = tmp_path / "tweets.json"
    path.write_text(
        json.dumps({"tweets": [_post(index) for index in range(POST_COUNT)]}),
        encoding="utf-8",
    )

    tweets = load_tweets_from_json(path)

    assert len(tweets) == POST_COUNT
    assert {tweet.author_id for tweet in tweets[:100]} == {f"user-{index}" for index in range(100)}


@pytest.mark.stress
def test_stream_10000_posts_without_waiting():
    async def collect_ids() -> list[str]:
        tweets = load_tweets_from_json_payload()
        streamer = TweetStreamer(tweets, IngestionStreamConfig(interval_seconds=0))
        return [tweet.id async for tweet in streamer.stream()]

    ids = asyncio.run(collect_ids())

    assert len(ids) == POST_COUNT
    assert ids[:3] == ["0", "1", "2"]
    assert ids[-1] == str(POST_COUNT - 1)


@pytest.mark.stress
def test_stream_10000_posts_applies_effective_sleep_between_items(monkeypatch):
    async def collect_count() -> int:
        sleeps = []

        async def fake_sleep(seconds: float) -> None:
            sleeps.append(seconds)

        monkeypatch.setattr(asyncio, "sleep", fake_sleep)
        tweets = load_tweets_from_json_payload()
        config = IngestionStreamConfig(interval_seconds=2.0, replay_speed_multiplier=4.0)
        streamer = TweetStreamer(tweets, config)

        count = 0
        async for _ in streamer.stream():
            count += 1

        assert len(sleeps) == POST_COUNT - 1
        assert set(sleeps) == {0.5}
        return count

    assert asyncio.run(collect_count()) == POST_COUNT


def load_tweets_from_json_payload():
    from pydantic import TypeAdapter

    from app.ingestion.models import Tweet

    return TypeAdapter(list[Tweet]).validate_python([_post(index) for index in range(POST_COUNT)])
