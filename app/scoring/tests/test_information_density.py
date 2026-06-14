from app.scoring import InformationDensityScorer, ScoreReason, score_information_density


def test_score_increases_for_positive_information_signals():
    scorer = InformationDensityScorer()

    result = scorer.score(
        "OpenAI reported 42 updates on 2026-06-14. Details: https://example.com/report"
    )

    assert result.score > 0.8
    assert result.reasons == [
        ScoreReason.HAS_NUMBERS.value,
        ScoreReason.HAS_DATES.value,
        ScoreReason.HAS_URLS.value,
        ScoreReason.HAS_NAMED_ENTITIES.value,
    ]


def test_score_decreases_for_low_quality_signals():
    scorer = InformationDensityScorer()

    result = scorer.score("SHOCKING NEWS!!! YOU WON'T BELIEVE THIS \U0001F680\U0001F680")

    assert result.score == 0.0
    assert ScoreReason.HAS_EMOJIS.value in result.reasons
    assert ScoreReason.HAS_CLICKBAIT.value in result.reasons
    assert ScoreReason.HAS_ALL_CAPS.value in result.reasons
    assert ScoreReason.HAS_EXCESSIVE_PUNCTUATION.value in result.reasons


def test_named_entities_include_handles_and_multiword_names():
    scorer = InformationDensityScorer()

    handle_result = scorer.score("@SSTL posted an update")
    name_result = scorer.score("Jane Doe joined New York briefing")

    assert ScoreReason.HAS_NAMED_ENTITIES.value in handle_result.reasons
    assert ScoreReason.HAS_NAMED_ENTITIES.value in name_result.reasons


def test_sentence_initial_capitalized_word_is_not_named_entity_by_itself():
    scorer = InformationDensityScorer()

    result = scorer.score("Today we checked the system health")

    assert ScoreReason.HAS_NAMED_ENTITIES.value not in result.reasons


def test_empty_text_scores_zero_with_reason():
    scorer = InformationDensityScorer()

    result = scorer.score("   ")

    assert result.score == 0.0
    assert result.reasons == [ScoreReason.EMPTY_TEXT.value]


def test_function_returns_required_dictionary_shape():
    result = score_information_density("NASA shared 3 updates on Jan 12, 2026")

    assert set(result) == {"score", "reasons"}
    assert isinstance(result["score"], float)
    assert isinstance(result["reasons"], list)
    assert 0.0 <= result["score"] <= 1.0
