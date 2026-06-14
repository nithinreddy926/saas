from __future__ import annotations

import re
from collections.abc import Iterable
from enum import StrEnum
from math import isfinite

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ScoreReason(StrEnum):
    HAS_NUMBERS = "contains numbers"
    HAS_DATES = "contains dates"
    HAS_URLS = "contains URLs"
    HAS_NAMED_ENTITIES = "contains named entities"
    HAS_EMOJIS = "contains emojis"
    HAS_CLICKBAIT = "contains clickbait language"
    HAS_ALL_CAPS = "contains all-caps text"
    HAS_EXCESSIVE_PUNCTUATION = "contains excessive punctuation"
    EMPTY_TEXT = "text is empty"


class ScoreResult(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    reasons: list[str] = Field(default_factory=list)


class InformationDensityConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    base_score: float = Field(default=0.2, ge=0.0, le=1.0)
    number_weight: float = Field(default=0.18, ge=0.0)
    date_weight: float = Field(default=0.2, ge=0.0)
    url_weight: float = Field(default=0.16, ge=0.0)
    named_entity_weight: float = Field(default=0.18, ge=0.0)
    emoji_penalty: float = Field(default=0.12, ge=0.0)
    clickbait_penalty: float = Field(default=0.22, ge=0.0)
    all_caps_penalty: float = Field(default=0.18, ge=0.0)
    excessive_punctuation_penalty: float = Field(default=0.14, ge=0.0)
    all_caps_min_letters: int = Field(default=8, ge=1)
    all_caps_ratio: float = Field(default=0.75, ge=0.0, le=1.0)

    @field_validator(
        "base_score",
        "number_weight",
        "date_weight",
        "url_weight",
        "named_entity_weight",
        "emoji_penalty",
        "clickbait_penalty",
        "all_caps_penalty",
        "excessive_punctuation_penalty",
        "all_caps_ratio",
    )
    @classmethod
    def require_finite_float(cls, value: float) -> float:
        if not isfinite(value):
            raise ValueError("value must be finite")
        return value


class InformationDensityScorer:
    """Scores compact text for factual density and low-quality amplification signals."""

    _url_pattern = re.compile(r"\b(?:https?://|www\.)[^\s<>()]+", re.IGNORECASE)
    _number_pattern = re.compile(r"(?<![\w.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?(?![\w.])")
    _date_pattern = re.compile(
        r"\b(?:"
        r"\d{4}-\d{2}-\d{2}|"
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:,\s*\d{4})?|"
        r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?(?:\s+\d{4})?"
        r")\b",
        re.IGNORECASE,
    )
    _named_entity_pattern = re.compile(
        r"\b(?:"
        r"(?:[A-Z][a-z]+|[A-Z][A-Z0-9]{1,})(?:\s+(?:[A-Z][a-z]+|[A-Z][A-Z0-9]{1,})){0,3}|"
        r"@[A-Za-z0-9_]{2,}"
        r")\b"
    )
    _emoji_pattern = re.compile(
        "["
        "\U0001F1E6-\U0001F1FF"
        "\U0001F300-\U0001F5FF"
        "\U0001F600-\U0001F64F"
        "\U0001F680-\U0001F6FF"
        "\U0001F700-\U0001F77F"
        "\U0001F780-\U0001F7FF"
        "\U0001F800-\U0001F8FF"
        "\U0001F900-\U0001F9FF"
        "\U0001FA70-\U0001FAFF"
        "\u2600-\u27BF"
        "]"
    )
    _excessive_punctuation_pattern = re.compile(r"(?:[!?]{3,}|\.{4,}|(?:[!?]\s*){4,})")
    _letter_pattern = re.compile(r"[A-Za-z]")
    _uppercase_letter_pattern = re.compile(r"[A-Z]")

    _clickbait_phrases = frozenset(
        {
            "you won't believe",
            "you wont believe",
            "shocking",
            "mind-blowing",
            "mind blowing",
            "secret trick",
            "one weird trick",
            "what happens next",
            "will blow your mind",
            "must see",
            "can't miss",
            "cant miss",
            "unbelievable",
            "doctors hate",
            "this changes everything",
        }
    )

    def __init__(self, config: InformationDensityConfig | None = None) -> None:
        self._config = config or InformationDensityConfig()

    def score(self, text: str) -> ScoreResult:
        normalized = text.strip()
        if not normalized:
            return ScoreResult(score=0.0, reasons=[ScoreReason.EMPTY_TEXT.value])

        score = self._config.base_score
        reasons: list[str] = []

        for reason, weight, detected in self._positive_signals(normalized):
            if detected:
                score += weight
                reasons.append(reason.value)

        for reason, penalty, detected in self._negative_signals(normalized):
            if detected:
                score -= penalty
                reasons.append(reason.value)

        return ScoreResult(score=round(_clamp(score), 4), reasons=reasons)

    def _positive_signals(self, text: str) -> Iterable[tuple[ScoreReason, float, bool]]:
        yield ScoreReason.HAS_NUMBERS, self._config.number_weight, bool(self._number_pattern.search(text))
        yield ScoreReason.HAS_DATES, self._config.date_weight, bool(self._date_pattern.search(text))
        yield ScoreReason.HAS_URLS, self._config.url_weight, bool(self._url_pattern.search(text))
        yield (
            ScoreReason.HAS_NAMED_ENTITIES,
            self._config.named_entity_weight,
            self._has_named_entity(text),
        )

    def _negative_signals(self, text: str) -> Iterable[tuple[ScoreReason, float, bool]]:
        yield ScoreReason.HAS_EMOJIS, self._config.emoji_penalty, bool(self._emoji_pattern.search(text))
        yield ScoreReason.HAS_CLICKBAIT, self._config.clickbait_penalty, self._has_clickbait(text)
        yield ScoreReason.HAS_ALL_CAPS, self._config.all_caps_penalty, self._has_all_caps(text)
        yield (
            ScoreReason.HAS_EXCESSIVE_PUNCTUATION,
            self._config.excessive_punctuation_penalty,
            bool(self._excessive_punctuation_pattern.search(text)),
        )

    def _has_named_entity(self, text: str) -> bool:
        candidates = [match.group(0) for match in self._named_entity_pattern.finditer(text)]
        return any(not self._looks_like_sentence_start_only(candidate, text) for candidate in candidates)

    def _looks_like_sentence_start_only(self, candidate: str, text: str) -> bool:
        if candidate.startswith("@"):
            return False
        if " " in candidate or candidate.isupper():
            return False
        return text.startswith(candidate)

    def _has_clickbait(self, text: str) -> bool:
        lowered = text.casefold()
        return any(phrase in lowered for phrase in self._clickbait_phrases)

    def _has_all_caps(self, text: str) -> bool:
        letters = self._letter_pattern.findall(text)
        if len(letters) < self._config.all_caps_min_letters:
            return False
        uppercase_letters = self._uppercase_letter_pattern.findall(text)
        return len(uppercase_letters) / len(letters) >= self._config.all_caps_ratio


def score_information_density(text: str) -> dict[str, object]:
    """Return an API-friendly information density score payload."""

    result = InformationDensityScorer().score(text)
    return result.model_dump()


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))
