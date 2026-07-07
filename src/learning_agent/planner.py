"""Pure deterministic draft planning for the MVP."""

from __future__ import annotations

from learning_agent.schema import (
    CanonicalLearningInput,
    DraftLearningPlan,
    LearningExercise,
    LearningUnit,
    ReviewStatus,
)

PLAN_VERSION = "1.0"

_UNIT_TITLES = {
    1: ("Focused study",),
    2: ("Foundations", "Practice and review"),
    3: ("Foundations", "Core application", "Practice and review"),
    4: (
        "Foundations",
        "Core concepts",
        "Applied practice",
        "Review and next steps",
    ),
}


def create_draft_plan(learner_input: CanonicalLearningInput) -> DraftLearningPlan:
    """Convert canonical input into a deterministic, unaccepted draft plan."""

    if not isinstance(learner_input, CanonicalLearningInput):
        raise TypeError("learner_input must be CanonicalLearningInput")

    unit_count = min(
        _unit_count_for_budget(learner_input.time_budget_minutes),
        learner_input.time_budget_minutes,
    )
    allocations = _allocate_minutes(
        learner_input.time_budget_minutes,
        unit_count,
    )
    titles = _UNIT_TITLES[unit_count]

    units = tuple(
        _create_unit(
            learner_input=learner_input,
            sequence=index,
            title=titles[index - 1],
            allocated_minutes=allocations[index - 1],
        )
        for index in range(1, unit_count + 1)
    )
    exercises = tuple(
        _create_exercise(learner_input, unit)
        for unit in units
    )

    return DraftLearningPlan(
        learner_request=learner_input,
        plan_version=PLAN_VERSION,
        review_status=ReviewStatus.DRAFT,
        units=units,
        exercises=exercises,
    )


def _unit_count_for_budget(total_minutes: int) -> int:
    if total_minutes <= 60:
        return 2
    if total_minutes <= 240:
        return 3
    return 4


def _allocate_minutes(total_minutes: int, unit_count: int) -> tuple[int, ...]:
    base_minutes, remainder = divmod(total_minutes, unit_count)
    return tuple(
        base_minutes + (1 if index < remainder else 0)
        for index in range(unit_count)
    )


def _create_unit(
    *,
    learner_input: CanonicalLearningInput,
    sequence: int,
    title: str,
    allocated_minutes: int,
) -> LearningUnit:
    unit_id = f"unit-{sequence:03d}"
    return LearningUnit(
        unit_id=unit_id,
        sequence=sequence,
        title=title,
        allocated_minutes=allocated_minutes,
        objective=(
            f"Use {title.lower()} work on {learner_input.topic} to progress "
            f"toward: {learner_input.learning_goal}."
        ),
        completion_check=(
            f"Explain what was completed in {unit_id} and identify one "
            "remaining question."
        ),
    )


def _create_exercise(
    learner_input: CanonicalLearningInput,
    unit: LearningUnit,
) -> LearningExercise:
    sequence = unit.sequence
    return LearningExercise(
        exercise_id=f"exercise-{sequence:03d}",
        sequence=sequence,
        unit_id=unit.unit_id,
        instruction=(
            f"Complete one {learner_input.current_level.value}-level practice "
            f"task for {unit.title.lower()} in {learner_input.topic}."
        ),
    )
