import re
import time
import yaml
from enum import StrEnum
from math import isfinite
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.scoring.cache import get_cached_score, set_cached_score
from app.scoring.hybrid_executor import ExecutionMode, hybrid_executor
from app.scoring.observability import metrics, structured_log


def load_yaml_config() -> dict:
    try:
        with open("config/density.yaml", "r", encoding="utf-8") as config_file:
            return yaml.safe_load(config_file) or {}
    except Exception:
        return {}


YAML_CONFIG = load_yaml_config()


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
    MAX_LENGTH_EXCEEDED = "text exceeds maximum length limit"


class ScoreResult(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    reasons: list[str] = Field(default_factory=list)


class ScorePayload(dict):
    @property
    def score(self) -> float:
        return self["score"]

    @property
    def reasons(self) -> list[str]:
        return self["reasons"]

    def model_dump(self) -> dict:
        return dict(self)


class InformationDensityConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    base_score: float = Field(default=YAML_CONFIG.get("scoring", {}).get("base_score", 0.2), ge=0.0, le=1.0)
    number_weight: float = Field(default=YAML_CONFIG.get("scoring", {}).get("number_weight", 0.18), ge=0.0)
    date_weight: float = Field(default=YAML_CONFIG.get("scoring", {}).get("date_weight", 0.2), ge=0.0)
    url_weight: float = Field(default=YAML_CONFIG.get("scoring", {}).get("url_weight", 0.16), ge=0.0)
    named_entity_weight: float = Field(default=YAML_CONFIG.get("scoring", {}).get("named_entity_weight", 0.18), ge=0.0)
    emoji_penalty: float = Field(default=YAML_CONFIG.get("scoring", {}).get("emoji_penalty", 0.12), ge=0.0)
    clickbait_penalty: float = Field(default=YAML_CONFIG.get("scoring", {}).get("clickbait_penalty", 0.22), ge=0.0)
    all_caps_penalty: float = Field(default=YAML_CONFIG.get("scoring", {}).get("all_caps_penalty", 0.18), ge=0.0)
    excessive_punctuation_penalty: float = Field(default=YAML_CONFIG.get("scoring", {}).get("excessive_punctuation_penalty", 0.14), ge=0.0)
    all_caps_min_letters: int = Field(default=YAML_CONFIG.get("scoring", {}).get("all_caps_min_letters", 8), ge=1)
    all_caps_ratio: float = Field(default=YAML_CONFIG.get("scoring", {}).get("all_caps_ratio", 0.75), ge=0.0, le=1.0)
    max_text_length: int = Field(default=YAML_CONFIG.get("limits", {}).get("max_text_length", 10000), ge=1)

    @field_validator("*", mode="before")
    @classmethod
    def require_finite_float(cls, value: Any) -> Any:
        if isinstance(value, float) and not isfinite(value):
            raise ValueError("value must be finite")
        return value


_url_pattern = re.compile(r"\b(?:https?://|www\.)[^\s<>()]+", re.IGNORECASE)
_number_pattern = re.compile(r"(?<![\w.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?(?![\w.])")
_date_pattern = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:,\s*\d{4})?|"
    r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?(?:\s+\d{4})?)\b",
    re.IGNORECASE,
)
_named_entity_pattern = re.compile(
    r"\b(?:(?:[A-Z][a-z]+|[A-Z][A-Z0-9]{1,})(?:\s+(?:[A-Z][a-z]+|[A-Z][A-Z0-9]{1,})){0,3}|"
    r"@[A-Za-z0-9_]{2,})\b"
)
_emoji_pattern = re.compile(r"[\U0001F1E6-\U0001F1FF\U0001F300-\U0001FAFF\u2600-\u27BF]")
_excessive_punctuation_pattern = re.compile(r"(?:[!?]{3,}|\.{4,}|(?:[!?]\s*){4,})")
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


class InformationDensityScorer:
    """Enterprise-ready engine scoring text for factual density and noise signals."""

    def __init__(self, config: InformationDensityConfig | None = None) -> None:
        self._config = config or InformationDensityConfig()
        self._config_payload = self._config.model_dump()
        self.last_execution_mode: ExecutionMode | None = None

    def score(self, text: str) -> ScorePayload:
        t0 = time.perf_counter()
        try:
            normalized = text.strip()
            if not normalized:
                return _payload(0.0, [ScoreReason.EMPTY_TEXT.value])

            cached = get_cached_score(normalized)
            if cached:
                return ScorePayload(cached)

            result = ScorePayload(_score_single_text_worker(normalized, self._config_payload))
            set_cached_score(normalized, dict(result))
            return result
        finally:
            metrics.record_latency((time.perf_counter() - t0) * 1000)

    async def score_batch(self, texts: list[str], tenant_id: str = "default") -> list[dict]:
        t0 = time.perf_counter()
        mode, results = await hybrid_executor.execute(
            texts,
            self._config_payload,
            _score_batch_worker,
            _score_batch_worker,
        )
        self.last_execution_mode = mode
        latency_ms = (time.perf_counter() - t0) * 1000
        metrics.record_latency(latency_ms, is_batch=True)
        structured_log(
            "INFO",
            tenant_id,
            "Batch processed",
            batch_size=len(texts),
            latency_ms=latency_ms,
            execution_mode=mode.value,
        )
        return results


def _score_single_text_worker(text: str, config_payload: dict[str, Any]) -> dict[str, Any]:
    if len(text) > config_payload["max_text_length"]:
        return ScoreResult(score=0.0, reasons=[ScoreReason.MAX_LENGTH_EXCEEDED.value]).model_dump()

    normalized = text.strip()
    if not normalized:
        return ScoreResult(score=0.0, reasons=[ScoreReason.EMPTY_TEXT.value]).model_dump()

    score = config_payload["base_score"]
    reasons: list[str] = []

    if _number_pattern.search(normalized):
        score += config_payload["number_weight"]
        reasons.append(ScoreReason.HAS_NUMBERS.value)
    if _date_pattern.search(normalized):
        score += config_payload["date_weight"]
        reasons.append(ScoreReason.HAS_DATES.value)
    if _url_pattern.search(normalized):
        score += config_payload["url_weight"]
        reasons.append(ScoreReason.HAS_URLS.value)
    if _has_named_entity(normalized):
        score += config_payload["named_entity_weight"]
        reasons.append(ScoreReason.HAS_NAMED_ENTITIES.value)

    if _emoji_pattern.search(normalized):
        score -= config_payload["emoji_penalty"]
        reasons.append(ScoreReason.HAS_EMOJIS.value)
    if _has_clickbait(normalized):
        score -= config_payload["clickbait_penalty"]
        reasons.append(ScoreReason.HAS_CLICKBAIT.value)
    if _has_all_caps(normalized, config_payload["all_caps_min_letters"], config_payload["all_caps_ratio"]):
        score -= config_payload["all_caps_penalty"]
        reasons.append(ScoreReason.HAS_ALL_CAPS.value)
    if _excessive_punctuation_pattern.search(normalized):
        score -= config_payload["excessive_punctuation_penalty"]
        reasons.append(ScoreReason.HAS_EXCESSIVE_PUNCTUATION.value)

    return ScoreResult(score=max(0.0, min(1.0, score)), reasons=reasons).model_dump()


def _score_batch_worker(texts: list[str], config_payload: dict[str, Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for text in texts:
        try:
            results.append(_score_single_text_worker(text, config_payload))
        except Exception as exc:
            metrics.record_error()
            structured_log("ERROR", "batch_worker", "Payload parse failure routed to DLQ", error=str(exc))
            results.append(ScoreResult(score=0.0, reasons=["DLQ routed"]).model_dump())
    return results


def _has_named_entity(text: str) -> bool:
    for match in _named_entity_pattern.finditer(text):
        candidate = match.group(0)
        if candidate.startswith("@"):
            return True
        if " " in candidate or candidate.isupper():
            return True
        if not text.startswith(candidate):
            return True
    return False


def _has_clickbait(text: str) -> bool:
    lowered = text.casefold()
    return any(phrase in lowered for phrase in _clickbait_phrases)


def _has_all_caps(text: str, min_letters: int, ratio: float) -> bool:
    alpha_text = "".join(filter(str.isalpha, text))
    letters_count = len(alpha_text)
    if letters_count < min_letters:
        return False
    upper_count = sum(map(str.isupper, alpha_text))
    return (upper_count / letters_count) >= ratio


def score_information_density(text: str) -> dict[str, Any]:
    return dict(InformationDensityScorer().score(text))


def _payload(score: float, reasons: list[str]) -> ScorePayload:
    return ScorePayload(ScoreResult(score=score, reasons=reasons).model_dump())
