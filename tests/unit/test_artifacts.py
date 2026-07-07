from dataclasses import replace
from pathlib import Path

import pytest

from learning_agent.artifacts import (
    Artifact,
    ArtifactKind,
    ArtifactManifest,
    assert_complete_artifact_set,
    required_artifact_names,
    validate_artifact_manifest,
)
from learning_agent.planner import create_draft_plan
from learning_agent.review import accept_plan
from learning_agent.schema import CanonicalLearningInput


EXPECTED_NAMES = (
    "learn.md",
    "practice.ipynb",
    "solution.ipynb",
    "mistakes.md",
    "summary.md",
)


def make_accepted_plan():
    learner_input = CanonicalLearningInput.from_raw(
        topic="Graph theory",
        time_budget="30 minutes",
        current_level="intermediate",
        learning_goal="Understand shortest-path algorithms",
    )
    return accept_plan(create_draft_plan(learner_input))


def make_artifact(name: str) -> Artifact:
    kind = ArtifactKind.NOTEBOOK if name.endswith(".ipynb") else ArtifactKind.MARKDOWN
    exercise_ids = (
        ("exercise-001", "exercise-002")
        if name in {"practice.ipynb", "solution.ipynb"}
        else ()
    )
    return Artifact(
        name=name,
        kind=kind,
        content=f"validated placeholder content for {name}",
        related_unit_ids=("unit-001", "unit-002"),
        related_exercise_ids=exercise_ids,
    )


def make_manifest() -> ArtifactManifest:
    return ArtifactManifest(
        artifacts=tuple(make_artifact(name) for name in EXPECTED_NAMES)
    )


def test_required_artifact_names_returns_exact_contract() -> None:
    assert required_artifact_names() == EXPECTED_NAMES


def test_valid_complete_manifest_passes_validation() -> None:
    manifest = make_manifest()

    assert validate_artifact_manifest(manifest) is manifest
    assert_complete_artifact_set(manifest)


@pytest.mark.parametrize("missing_name", EXPECTED_NAMES)
def test_missing_required_artifact_is_rejected(missing_name: str) -> None:
    manifest = ArtifactManifest(
        artifacts=tuple(
            artifact
            for artifact in make_manifest().artifacts
            if artifact.name != missing_name
        )
    )

    with pytest.raises(ValueError, match=f"missing required artifact: {missing_name}"):
        validate_artifact_manifest(manifest)


def test_duplicate_artifact_name_is_rejected() -> None:
    manifest = make_manifest()
    duplicate = ArtifactManifest(artifacts=manifest.artifacts + (manifest.artifacts[0],))

    with pytest.raises(ValueError, match="duplicate artifact name"):
        validate_artifact_manifest(duplicate)


def test_unexpected_artifact_name_is_rejected() -> None:
    manifest = ArtifactManifest(
        artifacts=make_manifest().artifacts + (make_artifact("extra.md"),)
    )

    with pytest.raises(ValueError, match="unexpected artifact name"):
        validate_artifact_manifest(manifest)


def test_malformed_artifact_name_is_rejected() -> None:
    malformed = replace(make_manifest().artifacts[0], name="../learn.md")
    manifest = ArtifactManifest(
        artifacts=(malformed,) + make_manifest().artifacts[1:]
    )

    with pytest.raises(ValueError, match="malformed artifact name"):
        validate_artifact_manifest(manifest)


@pytest.mark.parametrize("content", ["", "   "])
def test_empty_artifact_content_is_rejected(content: str) -> None:
    empty = replace(make_manifest().artifacts[0], content=content)
    manifest = ArtifactManifest(artifacts=(empty,) + make_manifest().artifacts[1:])

    with pytest.raises(ValueError, match="empty artifact content"):
        validate_artifact_manifest(manifest)


def test_practice_and_solution_exercise_ids_must_match() -> None:
    artifacts = list(make_manifest().artifacts)
    artifacts[2] = replace(
        artifacts[2],
        related_exercise_ids=("exercise-001",),
    )

    with pytest.raises(ValueError, match="exercise IDs must match"):
        validate_artifact_manifest(ArtifactManifest(artifacts=tuple(artifacts)))


def test_artifact_unit_ids_must_exist_in_accepted_plan() -> None:
    artifacts = list(make_manifest().artifacts)
    artifacts[0] = replace(artifacts[0], related_unit_ids=("unit-999",))

    with pytest.raises(ValueError, match="unknown unit ID"):
        validate_artifact_manifest(
            ArtifactManifest(artifacts=tuple(artifacts)),
            accepted_plan=make_accepted_plan(),
        )


def test_artifact_exercise_ids_must_exist_in_accepted_plan() -> None:
    artifacts = list(make_manifest().artifacts)
    artifacts[1] = replace(
        artifacts[1],
        related_exercise_ids=("exercise-001", "exercise-999"),
    )
    artifacts[2] = replace(
        artifacts[2],
        related_exercise_ids=("exercise-001", "exercise-999"),
    )

    with pytest.raises(ValueError, match="unknown exercise ID"):
        validate_artifact_manifest(
            ArtifactManifest(artifacts=tuple(artifacts)),
            accepted_plan=make_accepted_plan(),
        )


def test_repeated_validation_is_deterministic() -> None:
    manifest = make_manifest()
    accepted_plan = make_accepted_plan()

    first = validate_artifact_manifest(manifest, accepted_plan=accepted_plan)
    second = validate_artifact_manifest(manifest, accepted_plan=accepted_plan)

    assert first == second == manifest


def test_artifact_validation_creates_no_output_package_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    validate_artifact_manifest(make_manifest(), accepted_plan=make_accepted_plan())

    assert list(tmp_path.iterdir()) == []
