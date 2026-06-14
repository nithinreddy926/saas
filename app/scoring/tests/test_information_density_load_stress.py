import pytest

from app.scoring import ScoreReason, score_information_density
from app.scoring.information_density import InformationDensityScorer

POST_COUNT = 10_000


def _dense_post(index: int) -> str:
    return (
        f"OpenAI City Team reported {index} incidents on 2026-06-14. "
        f"Details https://example.com/reports/{index}"
    )


def _noisy_post(index: int) -> str:
    return f"SHOCKING UPDATE {index}!!! YOU WON'T BELIEVE THIS \U0001F680"


@pytest.mark.load
def test_score_10000_information_dense_posts():
    scorer = InformationDensityScorer()

    results = [scorer.score(_dense_post(index)) for index in range(POST_COUNT)]

    assert len(results) == POST_COUNT
    assert all(0.0 <= result.score <= 1.0 for result in results)
    assert all(result.score >= 0.8 for result in results)
    assert all(ScoreReason.HAS_URLS.value in result.reasons for result in results)


@pytest.mark.load
def test_score_10000_noisy_posts_are_penalized():
    scorer = InformationDensityScorer()

    results = [scorer.score(_noisy_post(index)) for index in range(POST_COUNT)]

    assert len(results) == POST_COUNT
    assert all(0.0 <= result.score <= 1.0 for result in results)
    assert all(ScoreReason.HAS_CLICKBAIT.value in result.reasons for result in results)
    assert all(ScoreReason.HAS_EXCESSIVE_PUNCTUATION.value in result.reasons for result in results)


@pytest.mark.stress
def test_score_10000_mixed_posts_returns_required_payload_shape():
    payloads = [
        _dense_post(index) if index % 2 == 0 else _noisy_post(index)
        for index in range(POST_COUNT)
    ]

    results = [score_information_density(payload) for payload in payloads]

    assert len(results) == POST_COUNT
    assert all(set(result) == {"score", "reasons"} for result in results)
    assert all(isinstance(result["score"], float) for result in results)
    assert all(isinstance(result["reasons"], list) for result in results)
