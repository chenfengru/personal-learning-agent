import re
from pathlib import Path

import pytest

from learning_agent.artifacts import (
    Artifact,
    ArtifactKind,
    ArtifactManifest,
    validate_artifact_manifest,
)
from learning_agent.generators.markdown import (
    generate_learn_markdown,
    generate_markdown_artifacts,
    generate_mistakes_markdown,
    generate_summary_markdown,
)
from learning_agent.planner import create_draft_plan
from learning_agent.review import accept_plan, reject_plan
from learning_agent.schema import CanonicalLearningInput


def make_draft():
    learner_input = CanonicalLearningInput.from_raw(
        topic="Graph theory",
        time_budget="2 hours",
        current_level="intermediate",
        learning_goal="Understand shortest-path algorithms",
    )
    return create_draft_plan(learner_input)


def make_accepted_plan():
    return accept_plan(make_draft())


def make_rag_accepted_plan():
    learner_input = CanonicalLearningInput.from_raw(
        topic="RAG",
        time_budget="2 hours",
        current_level="beginner",
        learning_goal="Prepare for an AI engineering interview",
    )
    return accept_plan(create_draft_plan(learner_input))


@pytest.mark.parametrize(
    "unaccepted_plan",
    [make_draft(), reject_plan(make_draft())],
)
def test_generate_learn_markdown_rejects_unaccepted_plan(unaccepted_plan) -> None:
    with pytest.raises(ValueError, match="accepted"):
        generate_learn_markdown(unaccepted_plan)


def test_generate_learn_markdown_accepts_accepted_plan() -> None:
    artifact = generate_learn_markdown(make_accepted_plan())

    assert artifact.name == "learn.md"
    assert artifact.kind is ArtifactKind.MARKDOWN
    assert artifact.content


def test_learn_markdown_contains_required_plan_content() -> None:
    plan = make_accepted_plan()
    content = generate_learn_markdown(plan).content

    assert plan.learner_request.topic in content
    assert plan.learner_request.learning_goal in content
    assert plan.learner_request.current_level.value in content
    assert str(plan.learner_request.time_budget_minutes) in content
    for unit in plan.units:
        assert unit.unit_id in content
        assert unit.objective in content
        assert str(unit.allocated_minutes) in content
        assert unit.completion_check in content
    for exercise in plan.exercises:
        assert exercise.exercise_id in content
        assert exercise.unit_id in content


def test_rag_learn_markdown_includes_curated_sections() -> None:
    content = generate_learn_markdown(make_rag_accepted_plan()).content

    assert "## Overview" in content
    assert "## Core concepts" in content
    assert "## Pipeline" in content
    assert "## Mini practice" in content
    assert "## Completion checklist" in content
    for term in ("chunking", "embeddings", "retriever", "evaluation"):
        assert term in content.lower()


def test_mistakes_markdown_references_only_known_plan_ids() -> None:
    plan = make_accepted_plan()
    artifact = generate_mistakes_markdown(plan)
    referenced_ids = set(re.findall(r"(?:unit|exercise)-\d{3}", artifact.content))
    known_ids = {unit.unit_id for unit in plan.units} | {
        exercise.exercise_id for exercise in plan.exercises
    }

    assert referenced_ids
    assert referenced_ids <= known_ids
    assert set(artifact.related_unit_ids) <= known_ids
    assert set(artifact.related_exercise_ids) <= known_ids


def test_rag_mistakes_markdown_includes_topic_specific_mistakes() -> None:
    content = generate_mistakes_markdown(make_rag_accepted_plan()).content.lower()

    assert "rag-specific mistakes" in content
    assert "chunk" in content
    assert "hallucination" in content
    assert "retriever" in content


def test_summary_markdown_includes_all_units_in_plan_order() -> None:
    plan = make_accepted_plan()
    content = generate_summary_markdown(plan).content

    positions = [content.index(unit.unit_id) for unit in plan.units]

    assert positions == sorted(positions)
    assert "Next steps" in content
    assert "Review prompts" in content


def test_rag_summary_markdown_includes_topic_specific_recap() -> None:
    content = generate_summary_markdown(make_rag_accepted_plan()).content.lower()

    assert "rag recap" in content
    assert "query" in content
    assert "context construction" in content
    assert "evaluation" in content


def test_generated_markdown_artifact_names_are_exact() -> None:
    artifacts = generate_markdown_artifacts(make_accepted_plan())

    assert tuple(artifact.name for artifact in artifacts) == (
        "learn.md",
        "mistakes.md",
        "summary.md",
    )


def test_generated_markdown_artifacts_have_non_empty_content() -> None:
    artifacts = generate_markdown_artifacts(make_accepted_plan())

    assert all(artifact.content.strip() for artifact in artifacts)


def test_repeated_generation_is_identical() -> None:
    plan = make_accepted_plan()

    first = generate_markdown_artifacts(plan)
    second = generate_markdown_artifacts(plan)

    assert first == second


def test_markdown_generators_do_not_create_notebook_artifacts() -> None:
    names = {artifact.name for artifact in generate_markdown_artifacts(make_accepted_plan())}

    assert "practice.ipynb" not in names
    assert "solution.ipynb" not in names


def test_markdown_generators_do_not_write_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    generate_markdown_artifacts(make_accepted_plan())

    assert list(tmp_path.iterdir()) == []


def test_markdown_artifacts_pass_complete_manifest_validation() -> None:
    plan = make_accepted_plan()
    markdown_artifacts = {
        artifact.name: artifact
        for artifact in generate_markdown_artifacts(plan)
    }
    exercise_ids = tuple(exercise.exercise_id for exercise in plan.exercises)
    notebook_placeholders = {
        "practice.ipynb": Artifact(
            name="practice.ipynb",
            kind=ArtifactKind.NOTEBOOK,
            content="valid deterministic notebook placeholder",
            related_exercise_ids=exercise_ids,
        ),
        "solution.ipynb": Artifact(
            name="solution.ipynb",
            kind=ArtifactKind.NOTEBOOK,
            content="valid deterministic notebook placeholder",
            related_exercise_ids=exercise_ids,
        ),
    }
    manifest = ArtifactManifest(
        artifacts=(
            markdown_artifacts["learn.md"],
            notebook_placeholders["practice.ipynb"],
            notebook_placeholders["solution.ipynb"],
            markdown_artifacts["mistakes.md"],
            markdown_artifacts["summary.md"],
        )
    )

    assert validate_artifact_manifest(manifest, accepted_plan=plan) is manifest
