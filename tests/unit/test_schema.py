import pytest

from learning_agent.schema import (
    CanonicalLearningInput,
    CurrentLevel,
    Duration,
    PreferredLanguage,
    SourceKind,
)


def make_input(**overrides: object) -> CanonicalLearningInput:
    values: dict[str, object] = {
        "topic": "Python testing",
        "time_budget": "30 minutes",
        "current_level": "beginner",
        "learning_goal": "Write focused unit tests",
    }
    values.update(overrides)
    return CanonicalLearningInput.from_raw(**values)


def test_valid_minimal_input_is_canonical() -> None:
    learner_input = make_input()

    assert learner_input.topic == "Python testing"
    assert learner_input.time_budget_minutes == 30
    assert learner_input.current_level is CurrentLevel.BEGINNER
    assert learner_input.learning_goal == "Write focused unit tests"


def test_topic_and_learning_goal_are_trimmed() -> None:
    learner_input = make_input(
        topic="  Graph theory  ",
        learning_goal="  Understand shortest paths  ",
    )

    assert learner_input.topic == "Graph theory"
    assert learner_input.learning_goal == "Understand shortest paths"


def test_preferred_language_defaults_to_bilingual_chinese_english() -> None:
    assert make_input().preferred_language is PreferredLanguage.BILINGUAL_ZH_EN


@pytest.mark.parametrize(
    ("raw_language", "expected"),
    [
        ("bilingual_zh_en", PreferredLanguage.BILINGUAL_ZH_EN),
        ("BILINGUAL_ZH_EN", PreferredLanguage.BILINGUAL_ZH_EN),
        ("zh", PreferredLanguage.ZH),
        ("EN", PreferredLanguage.EN),
    ],
)
def test_supported_preferred_languages_are_case_insensitive(
    raw_language: str,
    expected: PreferredLanguage,
) -> None:
    assert make_input(preferred_language=raw_language).preferred_language is expected


@pytest.mark.parametrize(
    ("raw_level", "expected"),
    [
        ("beginner", CurrentLevel.BEGINNER),
        ("INTERMEDIATE", CurrentLevel.INTERMEDIATE),
        ("Advanced", CurrentLevel.ADVANCED),
    ],
)
def test_current_level_is_case_insensitive(
    raw_level: str,
    expected: CurrentLevel,
) -> None:
    assert make_input(current_level=raw_level).current_level is expected


def test_invalid_current_level_is_rejected() -> None:
    with pytest.raises(ValueError, match="current_level"):
        make_input(current_level="expert")


@pytest.mark.parametrize("topic", ["", "   "])
def test_blank_topic_is_rejected(topic: str) -> None:
    with pytest.raises(ValueError, match="topic"):
        make_input(topic=topic)


@pytest.mark.parametrize("learning_goal", ["", "   "])
def test_blank_learning_goal_is_rejected(learning_goal: str) -> None:
    with pytest.raises(ValueError, match="learning_goal"):
        make_input(learning_goal=learning_goal)


@pytest.mark.parametrize(
    ("raw_duration", "expected_minutes"),
    [
        ("30 minutes", 30),
        ("2 hours", 120),
        ("1 day", 1_440),
        (Duration(value=90, unit="minutes"), 90),
    ],
)
def test_time_budget_is_normalized_to_minutes(
    raw_duration: str | Duration,
    expected_minutes: int,
) -> None:
    assert make_input(time_budget=raw_duration).time_budget_minutes == expected_minutes


@pytest.mark.parametrize("time_budget", ["0 minutes", "-1 hour", "soon", ""])
def test_invalid_time_budget_is_rejected(time_budget: str) -> None:
    with pytest.raises(ValueError, match="time_budget"):
        make_input(time_budget=time_budget)


def test_absent_source_material_defaults_to_none_kind() -> None:
    learner_input = make_input()

    assert learner_input.source_material is None
    assert learner_input.source_kind is SourceKind.NONE
