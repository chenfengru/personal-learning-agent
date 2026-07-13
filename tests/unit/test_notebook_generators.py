import json
from pathlib import Path

import nbformat
import pytest

from learning_agent.artifacts import ArtifactManifest, validate_artifact_manifest
from learning_agent.generators.markdown import generate_markdown_artifacts
from learning_agent.generators.notebook import (
    generate_notebook_artifacts,
    generate_practice_notebook,
    generate_solution_notebook,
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
        topic="rag basics",
        time_budget="2 hours",
        current_level="beginner",
        learning_goal="Prepare for an AI engineering interview",
    )
    return accept_plan(create_draft_plan(learner_input))


def notebook_data(content: str) -> dict[str, object]:
    return json.loads(content)


def exercise_ids(content: str) -> list[str]:
    data = notebook_data(content)
    return [
        cell["metadata"]["exercise_id"]
        for cell in data["cells"]
        if "exercise_id" in cell["metadata"]
    ]


def test_practice_notebook_rejects_draft_plan() -> None:
    with pytest.raises(ValueError, match="accepted"):
        generate_practice_notebook(make_draft())


def test_solution_notebook_rejects_draft_plan() -> None:
    with pytest.raises(ValueError, match="accepted"):
        generate_solution_notebook(make_draft())


@pytest.mark.parametrize(
    "generator",
    [generate_practice_notebook, generate_solution_notebook],
)
def test_notebook_generators_reject_rejected_plan(generator) -> None:
    with pytest.raises(ValueError, match="accepted"):
        generator(reject_plan(make_draft()))


def test_practice_notebook_accepts_accepted_plan() -> None:
    artifact = generate_practice_notebook(make_accepted_plan())

    assert artifact.name == "practice.ipynb"
    assert notebook_data(artifact.content)["cells"]


def test_solution_notebook_accepts_accepted_plan() -> None:
    artifact = generate_solution_notebook(make_accepted_plan())

    assert artifact.name == "solution.ipynb"
    assert notebook_data(artifact.content)["cells"]


def test_generated_notebook_artifact_names_are_exact() -> None:
    artifacts = generate_notebook_artifacts(make_accepted_plan())

    assert tuple(artifact.name for artifact in artifacts) == (
        "practice.ipynb",
        "solution.ipynb",
    )


def test_practice_and_solution_contain_same_exercise_ids() -> None:
    practice, solution = generate_notebook_artifacts(make_accepted_plan())

    assert exercise_ids(practice.content) == exercise_ids(solution.content)


def test_practice_and_solution_preserve_plan_exercise_order() -> None:
    plan = make_accepted_plan()
    expected = [exercise.exercise_id for exercise in plan.exercises]
    practice, solution = generate_notebook_artifacts(plan)

    assert exercise_ids(practice.content) == expected
    assert exercise_ids(solution.content) == expected


def test_practice_notebook_exposes_no_worked_solution_content() -> None:
    content = generate_practice_notebook(make_accepted_plan()).content.lower()

    assert "worked solution" not in content
    assert "solution guidance" not in content
    assert "answer scaffold" not in content


def test_rag_practice_notebook_includes_specific_practice_tasks() -> None:
    content = generate_practice_notebook(make_rag_accepted_plan()).content.lower()

    assert "rag mini practice" in content
    assert "chunking" in content
    assert "retriever" in content
    assert "evaluation" in content
    assert "answer scaffold" not in content


def test_solution_notebook_includes_guidance_for_each_exercise() -> None:
    plan = make_accepted_plan()
    content = generate_solution_notebook(plan).content

    assert content.count("Solution guidance") == len(plan.exercises)
    for exercise in plan.exercises:
        assert exercise.exercise_id in content


def test_rag_solution_notebook_includes_deterministic_guidance() -> None:
    content = generate_solution_notebook(make_rag_accepted_plan()).content.lower()

    assert "rag solution guidance" in content
    assert "chunking" in content
    assert "context construction" in content
    assert "hallucination risk" in content


@pytest.mark.parametrize(
    "generator",
    [generate_practice_notebook, generate_solution_notebook],
)
def test_generated_notebook_is_valid_nbformat(generator) -> None:
    content = generator(make_accepted_plan()).content
    notebook = nbformat.reads(content, as_version=4)

    nbformat.validate(notebook)
    assert notebook.nbformat == 4
    assert notebook.nbformat_minor == 5
    assert all("execution_count" not in cell for cell in notebook.cells)
    assert all("id" in cell for cell in notebook.cells)


def test_repeated_notebook_generation_is_identical() -> None:
    plan = make_accepted_plan()

    first = generate_notebook_artifacts(plan)
    second = generate_notebook_artifacts(plan)

    assert first == second


def test_repeated_rag_generation_is_identical() -> None:
    plan = make_rag_accepted_plan()

    first_markdown = generate_markdown_artifacts(plan)
    second_markdown = generate_markdown_artifacts(plan)
    first_notebooks = generate_notebook_artifacts(plan)
    second_notebooks = generate_notebook_artifacts(plan)

    assert first_markdown == second_markdown
    assert first_notebooks == second_notebooks


def test_notebook_generators_do_not_write_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    generate_notebook_artifacts(make_accepted_plan())

    assert list(tmp_path.iterdir()) == []


def test_notebook_artifacts_pass_complete_manifest_validation() -> None:
    plan = make_accepted_plan()
    markdown = {artifact.name: artifact for artifact in generate_markdown_artifacts(plan)}
    practice, solution = generate_notebook_artifacts(plan)
    manifest = ArtifactManifest(
        artifacts=(
            markdown["learn.md"],
            practice,
            solution,
            markdown["mistakes.md"],
            markdown["summary.md"],
        )
    )

    assert validate_artifact_manifest(manifest, accepted_plan=plan) is manifest
