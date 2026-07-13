"""Deterministic Markdown projections of an accepted learning plan."""

from __future__ import annotations

from learning_agent.artifacts import Artifact, ArtifactKind
from learning_agent.content_templates import (
    ContentTemplate,
    resolve_content_template,
)
from learning_agent.review import require_accepted_plan
from learning_agent.schema import DraftLearningPlan, LearningExercise


def generate_learn_markdown(plan: DraftLearningPlan) -> Artifact:
    """Generate the structured learner guide without adding factual claims."""

    accepted_plan = require_accepted_plan(plan)
    request = accepted_plan.learner_request
    template = resolve_content_template(request.topic)
    exercises_by_unit = _exercises_by_unit(accepted_plan)
    lines = [
        f"# Learning Plan: {request.topic}",
        "",
        "## Learner request",
        "",
        f"- Learning goal: {request.learning_goal}",
        f"- Current level: {request.current_level.value}",
        f"- Total time budget: {request.time_budget_minutes} minutes",
        "",
    ]
    if template is not None:
        lines.extend(_template_learn_lines(template))
    lines.append("## Ordered units")

    for unit in accepted_plan.units:
        lines.extend(
            [
                "",
                f"### {unit.unit_id} — {unit.title}",
                "",
                f"- Minute allocation: {unit.allocated_minutes}",
                f"- Objective: {unit.objective}",
                f"- Completion check: {unit.completion_check}",
            ]
        )
        for exercise in exercises_by_unit[unit.unit_id]:
            lines.extend(
                [
                    f"- Exercise: {exercise.exercise_id} — {exercise.title}",
                    f"- Practice prompt: {exercise.instruction}",
                ]
            )

    return _markdown_artifact("learn.md", lines, accepted_plan)


def generate_mistakes_markdown(plan: DraftLearningPlan) -> Artifact:
    """Generate generic diagnostic prompts tied only to known plan IDs."""

    accepted_plan = require_accepted_plan(plan)
    template = resolve_content_template(accepted_plan.learner_request.topic)
    exercises_by_unit = _exercises_by_unit(accepted_plan)
    lines = [
        "# Mistakes and Corrections",
        "",
        (
            "Use these plan-linked prompts to diagnose learning difficulties. "
            "They do not assert topic-specific facts."
        ),
    ]
    if template is not None:
        lines.extend(_template_mistake_lines(template))

    for unit in accepted_plan.units:
        exercises = exercises_by_unit[unit.unit_id]
        exercise_ids = ", ".join(
            exercise.exercise_id for exercise in exercises
        )
        lines.extend(
            [
                "",
                f"## {unit.unit_id} — {unit.title}",
                "",
                f"- Related exercise IDs: {exercise_ids}",
                "",
                "### Observable symptom",
                "",
                (
                    "The learner cannot yet show that this completion check "
                    f"has been met: {unit.completion_check}"
                ),
                "",
                "### Correction guidance",
                "",
                (
                    f"Return to the objective for {unit.unit_id}, then retry "
                    f"{exercise_ids} using a smaller, explicit step."
                ),
                "",
                "### Reflection prompt",
                "",
                (
                    f"What changed in your explanation after revisiting "
                    f"{unit.unit_id} and {exercise_ids}?"
                ),
            ]
        )

    return _markdown_artifact("mistakes.md", lines, accepted_plan)


def generate_summary_markdown(plan: DraftLearningPlan) -> Artifact:
    """Generate a concise plan recap and ordered review checklists."""

    accepted_plan = require_accepted_plan(plan)
    request = accepted_plan.learner_request
    template = resolve_content_template(request.topic)
    lines = [
        f"# Summary: {request.topic}",
        "",
        "## Concise recap",
        "",
        (
            f"This reviewed plan organizes {request.time_budget_minutes} "
            f"minutes toward the learning goal: {request.learning_goal}"
        ),
    ]
    if template is not None:
        lines.extend(_template_summary_lines(template))
    lines.extend(
        [
            "",
            "## Ordered unit checklist",
            "",
        ]
    )
    lines.extend(
        f"- [ ] {unit.unit_id} — {unit.title}: {unit.objective}"
        for unit in accepted_plan.units
    )
    lines.extend(
        [
            "",
            "## Exercise checklist",
            "",
        ]
    )
    lines.extend(
        (
            f"- [ ] {exercise.exercise_id} for {exercise.unit_id} — "
            f"{exercise.title}"
        )
        for exercise in accepted_plan.exercises
    )
    lines.extend(
        [
            "",
            "## Next steps",
            "",
            "1. Complete the units and exercises in their listed order.",
            "2. Use each completion check to record evidence of progress.",
            "3. Revisit any unit whose completion check is not yet satisfied.",
            "",
            "## Review prompts",
            "",
            "- Which unit objective can you explain most clearly?",
            "- Which exercise needs another attempt?",
            "- What is the smallest useful next study action?",
        ]
    )

    return _markdown_artifact("summary.md", lines, accepted_plan)


def generate_markdown_artifacts(
    plan: DraftLearningPlan,
) -> tuple[Artifact, Artifact, Artifact]:
    """Generate only the three Markdown artifacts in stable contract order."""

    accepted_plan = require_accepted_plan(plan)
    return (
        generate_learn_markdown(accepted_plan),
        generate_mistakes_markdown(accepted_plan),
        generate_summary_markdown(accepted_plan),
    )


def _template_learn_lines(template: ContentTemplate) -> list[str]:
    lines = [
        "## Overview",
        "",
        template.overview,
        "",
        "## Core concepts",
        "",
    ]
    lines.extend(f"- {concept}" for concept in template.core_concepts)
    lines.extend(
        [
            "",
            "## Pipeline",
            "",
        ]
    )
    lines.extend(
        f"{index}. {step}"
        for index, step in enumerate(template.pipeline_steps, start=1)
    )
    lines.extend(
        [
            "",
            "## Simple architecture",
            "",
            template.architecture_explanation,
            "",
            "## Mini practice",
            "",
        ]
    )
    lines.extend(f"- {task}" for task in template.mini_tasks)
    lines.extend(
        [
            "",
            "## Completion checklist",
            "",
        ]
    )
    lines.extend(f"- [ ] {item}" for item in template.review_checklist)
    lines.append("")
    return lines


def _template_mistake_lines(template: ContentTemplate) -> list[str]:
    lines = [
        "",
        f"## {template.template_id.upper()}-specific mistakes",
        "",
    ]
    for mistake in template.mistakes:
        lines.extend(
            [
                f"### {mistake.title}",
                "",
                f"- Observable symptom: {mistake.symptom}",
                f"- Correction guidance: {mistake.correction}",
                f"- Reflection prompt: {mistake.reflection_prompt}",
                "",
            ]
        )
    return lines


def _template_summary_lines(template: ContentTemplate) -> list[str]:
    lines = [
        "",
        f"## {template.template_id.upper()} recap",
        "",
        (
            f"{template.display_name} starts with a query, uses retrieval to "
            "select evidence, builds context, and asks a generator or LLM to "
            "answer while evaluation checks retrieval quality, grounding, and "
            "hallucination risk."
        ),
        "",
        "## Topic next steps",
        "",
    ]
    lines.extend(f"- {step}" for step in template.next_steps)
    return lines


def _exercises_by_unit(
    plan: DraftLearningPlan,
) -> dict[str, tuple[LearningExercise, ...]]:
    return {
        unit.unit_id: tuple(
            exercise
            for exercise in plan.exercises
            if exercise.unit_id == unit.unit_id
        )
        for unit in plan.units
    }


def _markdown_artifact(
    name: str,
    lines: list[str],
    plan: DraftLearningPlan,
) -> Artifact:
    return Artifact(
        name=name,
        kind=ArtifactKind.MARKDOWN,
        content="\n".join(lines).rstrip() + "\n",
        related_unit_ids=tuple(unit.unit_id for unit in plan.units),
        related_exercise_ids=tuple(
            exercise.exercise_id for exercise in plan.exercises
        ),
    )
