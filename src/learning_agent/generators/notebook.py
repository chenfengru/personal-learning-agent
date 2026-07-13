"""Deterministic in-memory notebook projections of an accepted plan."""

from __future__ import annotations

import json

import nbformat

from learning_agent.artifacts import Artifact, ArtifactKind
from learning_agent.content_templates import (
    ContentTemplate,
    resolve_content_template,
)
from learning_agent.review import require_accepted_plan
from learning_agent.schema import DraftLearningPlan, LearningExercise, LearningUnit

_NBFORMAT = 4
_NBFORMAT_MINOR = 5


def generate_practice_notebook(plan: DraftLearningPlan) -> Artifact:
    """Generate learner-facing exercise cells without solution content."""

    accepted_plan = require_accepted_plan(plan)
    request = accepted_plan.learner_request
    template = resolve_content_template(request.topic)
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
    if template is not None:
        cells.append(_template_practice_cell(template))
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
    template = resolve_content_template(request.topic)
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
    if template is not None:
        cells.append(_template_solution_cell(template))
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


def _template_practice_cell(template: ContentTemplate) -> dict[str, object]:
    tasks = "\n".join(
        f"{index}. {task}"
        for index, task in enumerate(template.mini_tasks, start=1)
    )
    key_terms = ", ".join(template.key_terms)
    return _markdown_cell(
        cell_id=f"practice-{template.template_id}-mini-practice",
        role="template_practice",
        source=(
            f"## {template.template_id.upper()} mini practice\n\n"
            f"Topic: {template.display_name}\n\n"
            f"Key terms to use: {key_terms}\n\n"
            "Complete these topic-specific tasks before the plan exercises.\n\n"
            f"{tasks}\n\n"
            "Record your reasoning, assumptions, and open questions. Do not "
            "look at the guidance notebook until after your attempt."
        ),
    )


def _template_solution_cell(template: ContentTemplate) -> dict[str, object]:
    guidance = "\n".join(
        f"{index}. {step}"
        for index, step in enumerate(template.pipeline_steps, start=1)
    )
    return _markdown_cell(
        cell_id=f"solution-{template.template_id}-mini-practice",
        role="template_solution_guidance",
        source=(
            f"## {template.template_id.upper()} solution guidance\n\n"
            f"Topic: {template.display_name}\n\n"
            "Use this deterministic scaffold to review the mini practice.\n\n"
            "### Pipeline check\n\n"
            f"{guidance}\n\n"
            "### Answer scaffold\n\n"
            "- Chunking choice and tradeoff:\n"
            "- Retriever evidence check:\n"
            "- Context construction plan:\n"
            "- Evaluation signal:\n"
            "- Hallucination risk to watch:"
        ),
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
