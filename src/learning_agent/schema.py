"""Typed, deterministic validation for the MVP learner input contract."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Union


class CurrentLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class PreferredLanguage(str, Enum):
    BILINGUAL_ZH_EN = "bilingual_zh_en"
    ZH = "zh"
    EN = "en"


class SourceKind(str, Enum):
    NONE = "none"
    INLINE_TEXT = "inline_text"
    FILE_PATH = "file_path"


@dataclass(frozen=True, slots=True)
class Duration:
    """Structured duration accepted at the raw input boundary."""

    value: int
    unit: str


@dataclass(frozen=True, slots=True)
class SourceMaterial:
    """Explicitly tagged source input, avoiding text/path ambiguity."""

    kind: SourceKind
    value: str

    @classmethod
    def inline_text(cls, value: str) -> SourceMaterial:
        return cls(kind=SourceKind.INLINE_TEXT, value=value)

    @classmethod
    def file_path(cls, value: str) -> SourceMaterial:
        return cls(kind=SourceKind.FILE_PATH, value=value)


TimeBudget = Union[str, Duration]
LevelInput = Union[str, CurrentLevel]
LanguageInput = Union[str, PreferredLanguage]

_DURATION_PATTERN = re.compile(
    r"^(?P<value>[+-]?\d+)\s+(?P<unit>minutes?|hours?|days?)$",
    re.IGNORECASE,
)
_MINUTES_PER_UNIT = {
    "minute": 1,
    "hour": 60,
    "day": 1_440,
}
_SUPPORTED_SOURCE_SUFFIXES = {".md", ".txt"}


@dataclass(frozen=True, slots=True, init=False)
class CanonicalLearningInput:
    """Validated, normalized learner input consumed by later milestones."""

    topic: str
    time_budget_minutes: int
    current_level: CurrentLevel
    learning_goal: str
    preferred_language: PreferredLanguage
    source_material: str | None
    source_kind: SourceKind

    def __init__(
        self,
        *,
        topic: str,
        time_budget: TimeBudget,
        current_level: LevelInput,
        learning_goal: str,
        preferred_language: LanguageInput = PreferredLanguage.BILINGUAL_ZH_EN,
        source_material: SourceMaterial | None = None,
    ) -> None:
        normalized_topic = _normalize_required_text(topic, "topic")
        normalized_goal = _normalize_required_text(learning_goal, "learning_goal")
        normalized_level = _normalize_enum(
            current_level,
            CurrentLevel,
            "current_level",
        )
        normalized_language = _normalize_enum(
            preferred_language,
            PreferredLanguage,
            "preferred_language",
        )
        minutes = _normalize_duration(time_budget)
        source_kind, source_content = _normalize_source(source_material)

        object.__setattr__(self, "topic", normalized_topic)
        object.__setattr__(self, "time_budget_minutes", minutes)
        object.__setattr__(self, "current_level", normalized_level)
        object.__setattr__(self, "learning_goal", normalized_goal)
        object.__setattr__(self, "preferred_language", normalized_language)
        object.__setattr__(self, "source_material", source_content)
        object.__setattr__(self, "source_kind", source_kind)

    @classmethod
    def from_raw(
        cls,
        *,
        topic: str,
        time_budget: TimeBudget,
        current_level: LevelInput,
        learning_goal: str,
        preferred_language: LanguageInput = PreferredLanguage.BILINGUAL_ZH_EN,
        source_material: SourceMaterial | None = None,
    ) -> CanonicalLearningInput:
        """Validate raw boundary fields and return their canonical form."""

        return cls(
            topic=topic,
            time_budget=time_budget,
            current_level=current_level,
            learning_goal=learning_goal,
            preferred_language=preferred_language,
            source_material=source_material,
        )


def _normalize_required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be blank")
    return normalized


def _normalize_enum(
    value: str | CurrentLevel | PreferredLanguage,
    enum_type: type[CurrentLevel] | type[PreferredLanguage],
    field_name: str,
) -> CurrentLevel | PreferredLanguage:
    if isinstance(value, enum_type):
        return value
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")

    normalized = value.strip().lower()
    try:
        return enum_type(normalized)
    except ValueError as error:
        supported = ", ".join(member.value for member in enum_type)
        raise ValueError(
            f"{field_name} must be one of: {supported}"
        ) from error


def _normalize_duration(value: TimeBudget) -> int:
    if isinstance(value, Duration):
        amount = value.value
        unit = value.unit.strip().lower() if isinstance(value.unit, str) else ""
    elif isinstance(value, str):
        match = _DURATION_PATTERN.fullmatch(value.strip())
        if match is None:
            raise ValueError(
                "time_budget must be an unambiguous duration such as "
                "'30 minutes', '2 hours', or '1 day'"
            )
        amount = int(match.group("value"))
        unit = match.group("unit").lower()
    else:
        raise ValueError("time_budget must be a duration string or Duration")

    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise ValueError("time_budget must be greater than zero")

    singular_unit = unit[:-1] if unit.endswith("s") else unit
    multiplier = _MINUTES_PER_UNIT.get(singular_unit)
    if multiplier is None:
        raise ValueError("time_budget uses an unsupported duration unit")
    return amount * multiplier


def _normalize_source(
    source: SourceMaterial | None,
) -> tuple[SourceKind, str | None]:
    if source is None:
        return SourceKind.NONE, None
    if not isinstance(source, SourceMaterial):
        raise ValueError("source_material must be explicitly tagged")
    if not isinstance(source.value, str):
        raise ValueError("source_material value must be a string")

    value = source.value.strip()
    if not value:
        return SourceKind.NONE, None
    if source.kind is SourceKind.INLINE_TEXT:
        return SourceKind.INLINE_TEXT, value
    if source.kind is not SourceKind.FILE_PATH:
        raise ValueError("source_material has an unsupported source kind")

    path = Path(value).expanduser()
    if path.suffix.lower() not in _SUPPORTED_SOURCE_SUFFIXES:
        raise ValueError("source_material file must be .md or .txt")
    if not path.is_file():
        raise ValueError("source_material file path must be a readable file")
    try:
        content = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError) as error:
        raise ValueError("source_material file path must be a readable UTF-8 file") from error
    if not content:
        return SourceKind.NONE, None
    return SourceKind.FILE_PATH, content
