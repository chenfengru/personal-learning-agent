import pytest

from learning_agent.planner import create_draft_plan
from learning_agent.review import (
    ExerciseRevision,
    PlanRevision,
    UnitRevision,
    accept_plan,
    is_plan_accepted,
    reject_plan,
    require_accepted_plan,
    revise_plan,
)
from learning_agent.schema import CanonicalLearningInput, ReviewStatus


def make_draft(time_budget: str = "30 minutes"):
    learner_input = CanonicalLearningInput.from_raw(
        topic="Graph theory",
        time_budget=time_budget,
        current_level="intermediate",
        learning_goal="Understand shortest-path algorithms",
    )
    return create_draft_plan(learner_input)


def test_accepting_draft_sets_accepted_status() -> None:
    accepted = accept_plan(make_draft())

    assert accepted.review_status is ReviewStatus.ACCEPTED
    assert is_plan_accepted(accepted)


@pytest.mark.parametrize("transition", [accept_plan, reject_plan])
def test_accepting_non_draft_plan_is_rejected(transition) -> None:
    non_draft = transition(make_draft())

    with pytest.raises(ValueError, match="draft"):
        accept_plan(non_draft)


def test_rejecting_draft_sets_rejected_status() -> None:
    rejected = reject_plan(make_draft())

    assert rejected.review_status is ReviewStatus.REJECTED


def test_rejected_plan_is_not_accepted() -> None:
    assert not is_plan_accepted(reject_plan(make_draft()))


def test_accepted_plan_passes_require_accepted_plan() -> None:
    accepted = accept_plan(make_draft())

    assert require_accepted_plan(accepted) is accepted


def test_draft_plan_fails_require_accepted_plan() -> None:
    with pytest.raises(ValueError, match="accepted"):
        require_accepted_plan(make_draft())


def test_rejected_plan_fails_require_accepted_plan() -> None:
    with pytest.raises(ValueError, match="accepted"):
        require_accepted_plan(reject_plan(make_draft()))


def test_valid_revision_updates_supported_fields() -> None:
    revision = PlanRevision(
        unit_revisions=(
            UnitRevision(
                unit_id="unit-001",
                objective="Explain graph representations.",
                completion_check="Compare an edge list with an adjacency list.",
                allocated_minutes=17,
            ),
            UnitRevision(unit_id="unit-002", allocated_minutes=13),
        ),
        exercise_revisions=(
            ExerciseRevision(
                exercise_id="exercise-001",
                title="Representation practice",
                prompt="Represent one graph in two deterministic formats.",
            ),
        ),
    )

    revised = revise_plan(make_draft(), revision)

    assert revised.review_status is ReviewStatus.DRAFT
    assert revised.units[0].objective == "Explain graph representations."
    assert revised.units[0].completion_check == (
        "Compare an edge list with an adjacency list."
    )
    assert [unit.allocated_minutes for unit in revised.units] == [17, 13]
    assert revised.exercises[0].title == "Representation practice"
    assert revised.exercises[0].instruction == (
        "Represent one graph in two deterministic formats."
    )


def test_valid_revision_preserves_stable_unit_and_exercise_ids() -> None:
    draft = make_draft()
    revised = revise_plan(
        draft,
        PlanRevision(
            unit_revisions=(
                UnitRevision(unit_id="unit-001", objective="New objective"),
            ),
        ),
    )

    assert [unit.unit_id for unit in revised.units] == [
        unit.unit_id for unit in draft.units
    ]
    assert [exercise.exercise_id for exercise in revised.exercises] == [
        exercise.exercise_id for exercise in draft.exercises
    ]


def test_duplicate_unit_revision_ids_are_rejected() -> None:
    revision = PlanRevision(
        unit_revisions=(
            UnitRevision(unit_id="unit-001", objective="First"),
            UnitRevision(unit_id="unit-001", objective="Second"),
        ),
    )

    with pytest.raises(ValueError, match="duplicate unit IDs"):
        revise_plan(make_draft(), revision)


def test_duplicate_exercise_revision_ids_are_rejected() -> None:
    revision = PlanRevision(
        exercise_revisions=(
            ExerciseRevision(exercise_id="exercise-001", prompt="First"),
            ExerciseRevision(exercise_id="exercise-001", prompt="Second"),
        ),
    )

    with pytest.raises(ValueError, match="duplicate exercise IDs"):
        revise_plan(make_draft(), revision)


@pytest.mark.parametrize("minutes", [0, -1])
def test_zero_or_negative_minute_revision_is_rejected(minutes: int) -> None:
    revision = PlanRevision(
        unit_revisions=(
            UnitRevision(unit_id="unit-001", allocated_minutes=minutes),
        ),
    )

    with pytest.raises(ValueError, match="positive"):
        revise_plan(make_draft(), revision)


def test_minute_revision_with_total_mismatch_is_rejected() -> None:
    revision = PlanRevision(
        unit_revisions=(
            UnitRevision(unit_id="unit-001", allocated_minutes=20),
        ),
    )

    with pytest.raises(ValueError, match="time budget"):
        revise_plan(make_draft(), revision)


def test_rejected_plan_cannot_be_revised() -> None:
    rejected = reject_plan(make_draft())

    with pytest.raises(ValueError, match="draft"):
        revise_plan(rejected, PlanRevision())


def test_unknown_unit_or_exercise_ids_cannot_be_added() -> None:
    revision = PlanRevision(
        unit_revisions=(UnitRevision(unit_id="unit-999", objective="Unknown"),),
        exercise_revisions=(
            ExerciseRevision(exercise_id="exercise-999", prompt="Unknown"),
        ),
    )

    with pytest.raises(ValueError, match="unknown unit ID"):
        revise_plan(make_draft(), revision)


def test_repeated_accept_and_revise_operations_are_deterministic() -> None:
    revision = PlanRevision(
        unit_revisions=(
            UnitRevision(unit_id="unit-001", objective="Revised objective"),
        ),
        exercise_revisions=(
            ExerciseRevision(exercise_id="exercise-001", title="Revised exercise"),
        ),
    )

    first = accept_plan(revise_plan(make_draft(), revision)).serialize()
    second = accept_plan(revise_plan(make_draft(), revision)).serialize()

    assert first == second
