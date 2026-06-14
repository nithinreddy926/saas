import asyncio

import pytest

from app.ingestion.models import Tweet
from app.ingestion.streamer import IngestionStreamConfig, TweetStreamer


@pytest.mark.asyncio
async def test_streamer_yields_tweets_in_order():
    tweets = [Tweet(id="1", text="First"), Tweet(id="2", text="Second")]
    streamer = TweetStreamer(tweets, IngestionStreamConfig(interval_seconds=0))

    streamed = [tweet async for tweet in streamer.stream()]

    assert streamed == tweets


def test_replay_speed_multiplier_adjusts_effective_interval():
    config = IngestionStreamConfig(interval_seconds=2.0, replay_speed_multiplier=4.0)

    assert config.effective_interval_seconds == 0.5


@pytest.mark.asyncio
async def test_streamer_waits_between_tweets(monkeypatch):
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    tweets = [Tweet(id="1", text="First"), Tweet(id="2", text="Second"), Tweet(id="3", text="Third")]
    config = IngestionStreamConfig(interval_seconds=3.0, replay_speed_multiplier=1.5)
    streamer = TweetStreamer(tweets, config)

    streamed = [tweet async for tweet in streamer.stream()]

    assert streamed == tweets
    assert sleeps == [2.0, 2.0]
