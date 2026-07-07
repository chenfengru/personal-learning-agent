from pathlib import Path

import pytest

from learning_agent.planner import PLAN_VERSION, create_draft_plan
from learning_agent.schema import CanonicalLearningInput, ReviewStatus


def make_input(time_budget: str = "30 minutes") -> CanonicalLearningInput:
    return CanonicalLearningInput.from_raw(
        topic="Graph theory",
        time_budget=time_budget,
        current_level="intermediate",
        learning_goal="Understand and apply shortest-path algorithms",
    )


def test_valid_canonical_input_produces_draft_plan() -> None:
    learner_input = make_input()

    plan = create_draft_plan(learner_input)

    assert plan.learner_request == learner_input
    assert plan.plan_version == PLAN_VERSION
    assert plan.units
    assert plan.exercises


def test_review_status_is_draft() -> None:
    assert create_draft_plan(make_input()).review_status is ReviewStatus.DRAFT


def test_unit_ids_are_stable() -> None:
    plan = create_draft_plan(make_input("2 hours"))

    assert [unit.unit_id for unit in plan.units] == [
        "unit-001",
        "unit-002",
        "unit-003",
    ]


def test_exercise_ids_are_stable() -> None:
    plan = create_draft_plan(make_input("2 hours"))

    assert [exercise.exercise_id for exercise in plan.exercises] == [
        "exercise-001",
        "exercise-002",
        "exercise-003",
    ]


def test_unit_order_is_deterministic() -> None:
    first = create_draft_plan(make_input("2 hours"))
    second = create_draft_plan(make_input("2 hours"))

    assert first.units == second.units
    assert [unit.sequence for unit in first.units] == [1, 2, 3]


def test_exercise_order_is_deterministic() -> None:
    first = create_draft_plan(make_input("2 hours"))
    second = create_draft_plan(make_input("2 hours"))

    assert first.exercises == second.exercises
    assert [exercise.sequence for exercise in first.exercises] == [1, 2, 3]


@pytest.mark.parametrize("time_budget", ["31 minutes", "2 hours", "1 day"])
def test_allocated_minutes_sum_to_time_budget(time_budget: str) -> None:
    learner_input = make_input(time_budget)
    plan = create_draft_plan(learner_input)

    assert sum(unit.allocated_minutes for unit in plan.units) == (
        learner_input.time_budget_minutes
    )


@pytest.mark.parametrize("time_budget", ["1 minute", "30 minutes", "1 day"])
def test_all_units_have_positive_minutes(time_budget: str) -> None:
    plan = create_draft_plan(make_input(time_budget))

    assert all(unit.allocated_minutes > 0 for unit in plan.units)


def test_repeat_runs_have_identical_serialized_output() -> None:
    learner_input = make_input("241 minutes")

    first = create_draft_plan(learner_input).serialize()
    second = create_draft_plan(learner_input).serialize()

    assert first == second


def test_planner_does_not_create_output_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    create_draft_plan(make_input())

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("time_budget", "expected_units"),
    [
        ("30 minutes", 2),
        ("2 hours", 3),
        ("5 hours", 4),
    ],
)
def test_budget_band_selects_expected_unit_count(
    time_budget: str,
    expected_units: int,
) -> None:
    assert len(create_draft_plan(make_input(time_budget)).units) == expected_units


def test_remainder_minutes_are_assigned_in_stable_unit_order() -> None:
    plan = create_draft_plan(make_input("31 minutes"))

    assert [unit.allocated_minutes for unit in plan.units] == [16, 15]


def test_each_unit_has_objective_completion_check_and_exercise() -> None:
    plan = create_draft_plan(make_input("2 hours"))

    assert all(unit.objective for unit in plan.units)
    assert all(unit.completion_check for unit in plan.units)
    assert [exercise.unit_id for exercise in plan.exercises] == [
        unit.unit_id for unit in plan.units
    ]
