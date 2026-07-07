"""Deterministic in-memory notebook projections of an accepted plan."""

from __future__ import annotations

import json

import nbformat

from learning_agent.artifacts import Artifact, ArtifactKind
from learning_agent.review import require_accepted_plan
from learning_agent.schema import DraftLearningPlan, LearningExercise, LearningUnit

_NBFORMAT = 4
_NBFORMAT_MINOR = 5


def generate_practice_notebook(plan: DraftLearningPlan) -> Artifact:
    """Generate learner-facing exercise cells without solution content."""

    accepted_plan = require_accepted_plan(plan)
    request = accepted_plan.learner_request
    cells = [
        _markdown_cell(
            cell_id="practice-introduction",
            role="introduction",
            source=(
                f"# Practice: {request.topic}\n\n"
                f"Learning goal: {request.learning_goal}\n\n"
                "Complete the exercises in order and record your reasoning."
            ),
        )
    ]
    cells.extend(
        _practice_cell(exercise, accepted_plan)
        for exercise in accepted_plan.exercises
    )
    return _notebook_artifact(
        name="practice.ipynb",
        notebook_kind="practice",
        cells=cells,
        plan=accepted_plan,
    )


def generate_solution_notebook(plan: DraftLearningPlan) -> Artifact:
    """Generate deterministic guidance and answer scaffolds for exercises."""

    accepted_plan = require_accepted_plan(plan)
    request = accepted_plan.learner_request
    cells = [
        _markdown_cell(
            cell_id="solution-introduction",
            role="introduction",
            source=(
                f"# Solution Guidance: {request.topic}\n\n"
                "Use these deterministic scaffolds after attempting each "
                "practice exercise."
            ),
        )
    ]
    cells.extend(
        _solution_cell(exercise, accepted_plan)
        for exercise in accepted_plan.exercises
    )
    return _notebook_artifact(
        name="solution.ipynb",
        notebook_kind="solution",
        cells=cells,
        plan=accepted_plan,
    )


def generate_notebook_artifacts(
    plan: DraftLearningPlan,
) -> tuple[Artifact, Artifact]:
    """Generate practice then solution artifacts in stable contract order."""

    accepted_plan = require_accepted_plan(plan)
    return (
        generate_practice_notebook(accepted_plan),
        generate_solution_notebook(accepted_plan),
    )


def _practice_cell(
    exercise: LearningExercise,
    plan: DraftLearningPlan,
) -> dict[str, object]:
    unit = _unit_for_exercise(exercise, plan)
    return _markdown_cell(
        cell_id=f"practice-{exercise.exercise_id}",
        role="practice_prompt",
        exercise_id=exercise.exercise_id,
        unit_id=exercise.unit_id,
        source=(
            f"## {exercise.exercise_id} — {exercise.title}\n\n"
            f"Unit: `{exercise.unit_id}`\n\n"
            f"**Prompt:** {exercise.instruction}\n\n"
            f"**Completion check:** {unit.completion_check}\n\n"
            "### Learner response\n\n"
            "Record your approach, evidence, and remaining questions here."
        ),
    )


def _solution_cell(
    exercise: LearningExercise,
    plan: DraftLearningPlan,
) -> dict[str, object]:
    unit = _unit_for_exercise(exercise, plan)
    return _markdown_cell(
        cell_id=f"solution-{exercise.exercise_id}",
        role="solution_guidance",
        exercise_id=exercise.exercise_id,
        unit_id=exercise.unit_id,
        source=(
            f"## {exercise.exercise_id} — {exercise.title}\n\n"
            f"Unit: `{exercise.unit_id}`\n\n"
            f"**Prompt:** {exercise.instruction}\n\n"
            "### Solution guidance\n\n"
            f"1. Restate the unit objective: {unit.objective}\n"
            "2. Break the prompt into explicit steps and complete each step.\n"
            f"3. Check the response against: {unit.completion_check}\n\n"
            "### Answer scaffold\n\n"
            "- Approach:\n"
            "- Evidence from your work:\n"
            "- Completion-check result:\n"
            "- Remaining question:"
        ),
    )


def _markdown_cell(
    *,
    cell_id: str,
    role: str,
    source: str,
    exercise_id: str | None = None,
    unit_id: str | None = None,
) -> dict[str, object]:
    metadata = {"role": role}
    if exercise_id is not None:
        metadata["exercise_id"] = exercise_id
    if unit_id is not None:
        metadata["unit_id"] = unit_id
    return {
        "cell_type": "markdown",
        "id": cell_id,
        "metadata": metadata,
        "source": source,
    }


def _unit_for_exercise(
    exercise: LearningExercise,
    plan: DraftLearningPlan,
) -> LearningUnit:
    return next(unit for unit in plan.units if unit.unit_id == exercise.unit_id)


def _notebook_artifact(
    *,
    name: str,
    notebook_kind: str,
    cells: list[dict[str, object]],
    plan: DraftLearningPlan,
) -> Artifact:
    notebook = {
        "cells": cells,
        "metadata": {
            "language_info": {"name": "python"},
            "learning_agent": {
                "artifact_kind": notebook_kind,
                "plan_version": plan.plan_version,
            },
        },
        "nbformat": _NBFORMAT,
        "nbformat_minor": _NBFORMAT_MINOR,
    }
    nbformat.validate(nbformat.from_dict(notebook))
    content = json.dumps(
        notebook,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return Artifact(
        name=name,
        kind=ArtifactKind.NOTEBOOK,
        content=content,
        related_unit_ids=tuple(unit.unit_id for unit in plan.units),
        related_exercise_ids=tuple(
            exercise.exercise_id for exercise in plan.exercises
        ),
    )
