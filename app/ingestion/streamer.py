import asyncio
from collections.abc import AsyncIterator, Iterable

from pydantic import BaseModel, Field, computed_field

from app.ingestion.models import Tweet


class IngestionStreamConfig(BaseModel):
    """Timing controls for replaying ingested tweets."""

    interval_seconds: float = Field(default=1.0, ge=0.0)
    replay_speed_multiplier: float = Field(default=1.0, gt=0.0)

    @computed_field
    @property
    def effective_interval_seconds(self) -> float:
        return self.interval_seconds / self.replay_speed_multiplier


class TweetStreamer:
    """Async tweet replay stream."""

    def __init__(self, tweets: Iterable[Tweet], config: IngestionStreamConfig | None = None) -> None:
        self._tweets = list(tweets)
        self._config = config or IngestionStreamConfig()

    async def stream(self) -> AsyncIterator[Tweet]:
        for index, tweet in enumerate(self._tweets):
            if index > 0 and self._config.effective_interval_seconds > 0:
                await asyncio.sleep(self._config.effective_interval_seconds)
            yield tweet


async def stream_tweets(
    tweets: Iterable[Tweet],
    config: IngestionStreamConfig | None = None,
) -> AsyncIterator[Tweet]:
    streamer = TweetStreamer(tweets=tweets, config=config)
    async for tweet in streamer.stream():
        yield tweet
