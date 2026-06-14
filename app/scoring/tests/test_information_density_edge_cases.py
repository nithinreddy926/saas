import math

import pytest
from pydantic import ValidationError

from app.scoring.information_density import (
    InformationDensityConfig,
    InformationDensityScorer,
    ScoreReason,
)


@pytest.mark.parametrize(
    "text",
    [
        "Report 12.5% growth for 1,250 accounts",
        "Loss narrowed to -42 after 3 retries",
        "Version v2beta is not counted as a standalone number",
    ],
)
def test_number_detection_keeps_score_in_range(text):
    result = InformationDensityScorer().score(text)

    assert 0.0 <= result.score <= 1.0


@pytest.mark.parametrize(
    "text",
    [
        "Launch is scheduled for 2026-06-14",
        "Launch is scheduled for 06/14/2026",
        "Launch is scheduled for Jan 12, 2026",
        "Launch is scheduled for 12 January 2026",
    ],
)
def test_date_formats_are_recognized(text):
    result = InformationDensityScorer().score(text)

    assert ScoreReason.HAS_DATES.value in result.reasons


@pytest.mark.parametrize(
    "text",
    [
        "Read https://example.com/a?x=1",
        "Read www.example.com/report",
    ],
)
def test_url_formats_are_recognized(text):
    result = InformationDensityScorer().score(text)

    assert ScoreReason.HAS_URLS.value in result.reasons


@pytest.mark.parametrize(
    "text",
    [
        "Wow!!!",
        "Wait????",
        "No way!?!?",
        "Thinking....",
    ],
)
def test_excessive_punctuation_is_penalized(text):
    result = InformationDensityScorer().score(text)

    assert ScoreReason.HAS_EXCESSIVE_PUNCTUATION.value in result.reasons


def test_all_caps_short_acronym_is_not_penalized():
    result = InformationDensityScorer().score("NASA posted 3 updates")

    assert ScoreReason.HAS_ALL_CAPS.value not in result.reasons


def test_config_rejects_non_finite_numbers():
    with pytest.raises(ValidationError):
        InformationDensityConfig(base_score=math.nan)


def test_custom_config_can_force_clamp_to_one():
    scorer = InformationDensityScorer(
        InformationDensityConfig(
            base_score=1.0,
            number_weight=1.0,
            date_weight=1.0,
            url_weight=1.0,
            named_entity_weight=1.0,
        )
    )

    result = scorer.score("OpenAI posted 10 updates on 2026-06-14 at https://example.com")

    assert result.score == 1.0


def test_custom_config_can_force_clamp_to_zero():
    scorer = InformationDensityScorer(
        InformationDensityConfig(
            base_score=0.0,
            emoji_penalty=1.0,
            clickbait_penalty=1.0,
            all_caps_penalty=1.0,
            excessive_punctuation_penalty=1.0,
        )
    )

    result = scorer.score("SHOCKING!!! YOU WON'T BELIEVE THIS \U0001F525")

    assert result.score == 0.0
