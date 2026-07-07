"""Typed, deterministic validation for the MVP learner input contract."""

from __future__ import annotations

import json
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


class ReviewStatus(str, Enum):
    DRAFT = "draft"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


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


@dataclass(frozen=True, slots=True)
class LearningUnit:
    """One ordered, time-bounded unit in a draft learning plan."""

    unit_id: str
    sequence: int
    title: str
    allocated_minutes: int
    objective: str
    completion_check: str

    def __post_init__(self) -> None:
        expected_id = f"unit-{self.sequence:03d}"
        if self.sequence <= 0 or self.unit_id != expected_id:
            raise ValueError("unit_id and sequence must form a stable positive ID")
        if self.allocated_minutes <= 0:
            raise ValueError("unit allocated_minutes must be positive")
        for field_name in ("title", "objective", "completion_check"):
            if not getattr(self, field_name).strip():
                raise ValueError(f"unit {field_name} must not be blank")


@dataclass(frozen=True, slots=True)
class LearningExercise:
    """One ordered exercise associated with exactly one learning unit."""

    exercise_id: str
    sequence: int
    unit_id: str
    instruction: str
    title: str | None = None

    def __post_init__(self) -> None:
        expected_id = f"exercise-{self.sequence:03d}"
        if self.sequence <= 0 or self.exercise_id != expected_id:
            raise ValueError(
                "exercise_id and sequence must form a stable positive ID"
            )
        if not self.unit_id:
            raise ValueError("exercise unit_id must not be blank")
        if not self.instruction.strip():
            raise ValueError("exercise instruction must not be blank")
        if self.title is None:
            object.__setattr__(self, "title", f"Exercise {self.sequence:03d}")
        elif not self.title.strip():
            raise ValueError("exercise title must not be blank")


@dataclass(frozen=True, slots=True)
class DraftLearningPlan:
    """Immutable learning plan with an explicit human-review state."""

    learner_request: CanonicalLearningInput
    plan_version: str
    review_status: ReviewStatus
    units: tuple[LearningUnit, ...]
    exercises: tuple[LearningExercise, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.learner_request, CanonicalLearningInput):
            raise ValueError("learner_request must be CanonicalLearningInput")
        if not self.plan_version.strip():
            raise ValueError("plan_version must not be blank")
        if not isinstance(self.review_status, ReviewStatus):
            raise ValueError("review_status must be a supported review state")
        if not self.units:
            raise ValueError("a draft plan must contain at least one unit")
        if len(self.exercises) != len(self.units):
            raise ValueError("a draft plan must contain one exercise per unit")

        expected_sequences = list(range(1, len(self.units) + 1))
        if [unit.sequence for unit in self.units] != expected_sequences:
            raise ValueError("units must be in stable sequence order")
        if [exercise.sequence for exercise in self.exercises] != expected_sequences:
            raise ValueError("exercises must be in stable sequence order")
        if [exercise.unit_id for exercise in self.exercises] != [
            unit.unit_id for unit in self.units
        ]:
            raise ValueError("each exercise must align with its ordered unit")
        if sum(unit.allocated_minutes for unit in self.units) != (
            self.learner_request.time_budget_minutes
        ):
            raise ValueError("unit minutes must equal the learner time budget")

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-compatible representation with explicit field order."""

        request = self.learner_request
        return {
            "learner_request": {
                "topic": request.topic,
                "time_budget_minutes": request.time_budget_minutes,
                "current_level": request.current_level.value,
                "learning_goal": request.learning_goal,
                "preferred_language": request.preferred_language.value,
                "source_material": request.source_material,
                "source_kind": request.source_kind.value,
            },
            "plan_version": self.plan_version,
            "review_status": self.review_status.value,
            "units": [
                {
                    "unit_id": unit.unit_id,
                    "sequence": unit.sequence,
                    "title": unit.title,
                    "allocated_minutes": unit.allocated_minutes,
                    "objective": unit.objective,
                    "completion_check": unit.completion_check,
                }
                for unit in self.units
            ],
            "exercises": [
                {
                    "exercise_id": exercise.exercise_id,
                    "sequence": exercise.sequence,
                    "unit_id": exercise.unit_id,
                    "title": exercise.title,
                    "instruction": exercise.instruction,
                }
                for exercise in self.exercises
            ],
        }

    def serialize(self) -> str:
        """Serialize deterministically without volatile metadata."""

        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )


LearningPlan = DraftLearningPlan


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
