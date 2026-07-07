"""Pure, deterministic human-review transitions for learning plans."""

from __future__ import annotations

from dataclasses import dataclass, replace

from learning_agent.schema import (
    DraftLearningPlan,
    LearningExercise,
    LearningUnit,
    ReviewStatus,
)


@dataclass(frozen=True, slots=True)
class UnitRevision:
    """Supported updates for one existing learning unit."""

    unit_id: str
    objective: str | None = None
    completion_check: str | None = None
    allocated_minutes: int | None = None


@dataclass(frozen=True, slots=True)
class ExerciseRevision:
    """Supported updates for one existing learning exercise."""

    exercise_id: str
    title: str | None = None
    prompt: str | None = None


@dataclass(frozen=True, slots=True)
class PlanRevision:
    """A deterministic set of updates that cannot add or remove plan items."""

    unit_revisions: tuple[UnitRevision, ...] = ()
    exercise_revisions: tuple[ExerciseRevision, ...] = ()


def accept_plan(plan: DraftLearningPlan) -> DraftLearningPlan:
    """Accept a valid draft without changing its content or stable IDs."""

    _require_draft(plan)
    return replace(plan, review_status=ReviewStatus.ACCEPTED)


def reject_plan(plan: DraftLearningPlan) -> DraftLearningPlan:
    """Reject a valid draft, making it ineligible for generation."""

    _require_draft(plan)
    return replace(plan, review_status=ReviewStatus.REJECTED)


def revise_plan(
    plan: DraftLearningPlan,
    revision: PlanRevision,
) -> DraftLearningPlan:
    """Apply the supported revision subset while preserving plan structure."""

    _require_draft(plan)
    if not isinstance(revision, PlanRevision):
        raise TypeError("revision must be PlanRevision")

    _reject_duplicate_ids(
        [item.unit_id for item in revision.unit_revisions],
        "unit",
    )
    _reject_duplicate_ids(
        [item.exercise_id for item in revision.exercise_revisions],
        "exercise",
    )

    unit_updates = {item.unit_id: item for item in revision.unit_revisions}
    exercise_updates = {
        item.exercise_id: item for item in revision.exercise_revisions
    }
    _reject_unknown_ids(unit_updates, {unit.unit_id for unit in plan.units}, "unit")
    _reject_unknown_ids(
        exercise_updates,
        {exercise.exercise_id for exercise in plan.exercises},
        "exercise",
    )

    units = tuple(
        _revise_unit(unit, unit_updates.get(unit.unit_id))
        for unit in plan.units
    )
    exercises = tuple(
        _revise_exercise(exercise, exercise_updates.get(exercise.exercise_id))
        for exercise in plan.exercises
    )

    return replace(plan, units=units, exercises=exercises)


def is_plan_accepted(plan: object) -> bool:
    """Return whether a value is a validated plan in the accepted state."""

    return (
        isinstance(plan, DraftLearningPlan)
        and plan.review_status is ReviewStatus.ACCEPTED
    )


def require_accepted_plan(plan: DraftLearningPlan) -> DraftLearningPlan:
    """Return an accepted plan or reject it for future generator boundaries."""

    if not is_plan_accepted(plan):
        raise ValueError("plan must be accepted before generation")
    return plan


def _require_draft(plan: DraftLearningPlan) -> None:
    if not isinstance(plan, DraftLearningPlan):
        raise TypeError("plan must be a learning plan")
    if plan.review_status is not ReviewStatus.DRAFT:
        raise ValueError("review transitions require a draft plan")


def _reject_duplicate_ids(ids: list[str], item_name: str) -> None:
    if len(ids) != len(set(ids)):
        raise ValueError(f"revision contains duplicate {item_name} IDs")


def _reject_unknown_ids(
    revisions: dict[str, object],
    existing_ids: set[str],
    item_name: str,
) -> None:
    unknown_ids = sorted(set(revisions) - existing_ids)
    if unknown_ids:
        raise ValueError(f"revision contains unknown {item_name} ID: {unknown_ids[0]}")


def _revise_unit(
    unit: LearningUnit,
    revision: UnitRevision | None,
) -> LearningUnit:
    if revision is None:
        return unit
    if revision.allocated_minutes is not None and revision.allocated_minutes <= 0:
        raise ValueError("revised unit minutes must be positive")

    return replace(
        unit,
        objective=_revision_text(revision.objective, unit.objective, "objective"),
        completion_check=_revision_text(
            revision.completion_check,
            unit.completion_check,
            "completion_check",
        ),
        allocated_minutes=(
            unit.allocated_minutes
            if revision.allocated_minutes is None
            else revision.allocated_minutes
        ),
    )


def _revise_exercise(
    exercise: LearningExercise,
    revision: ExerciseRevision | None,
) -> LearningExercise:
    if revision is None:
        return exercise
    return replace(
        exercise,
        title=_revision_text(
            revision.title,
            exercise.title or "",
            "exercise title",
        ),
        instruction=_revision_text(
            revision.prompt,
            exercise.instruction,
            "exercise prompt",
        ),
    )


def _revision_text(value: str | None, current: str, field_name: str) -> str:
    if value is None:
        return current
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"revised {field_name} must not be blank")
    return value.strip()
