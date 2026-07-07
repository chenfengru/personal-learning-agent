"""In-memory artifact contracts and deterministic manifest validation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from learning_agent.review import require_accepted_plan
from learning_agent.schema import DraftLearningPlan


class ArtifactKind(str, Enum):
    MARKDOWN = "markdown"
    NOTEBOOK = "notebook"


@dataclass(frozen=True, slots=True)
class Artifact:
    """One proposed final artifact; validation occurs at manifest boundary."""

    name: str
    kind: ArtifactKind
    content: str
    related_unit_ids: tuple[str, ...] = ()
    related_exercise_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ArtifactManifest:
    """Ordered in-memory collection of proposed final artifacts."""

    artifacts: tuple[Artifact, ...]


_REQUIRED_ARTIFACT_NAMES = (
    "learn.md",
    "practice.ipynb",
    "solution.ipynb",
    "mistakes.md",
    "summary.md",
)
_SAFE_ARTIFACT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.(?:md|ipynb)$")


def required_artifact_names() -> tuple[str, ...]:
    """Return the complete required artifact contract in stable order."""

    return _REQUIRED_ARTIFACT_NAMES


def assert_complete_artifact_set(manifest: ArtifactManifest) -> None:
    """Raise when the manifest is not exactly the required five-name set."""

    if not isinstance(manifest, ArtifactManifest):
        raise TypeError("manifest must be ArtifactManifest")
    if any(not isinstance(artifact, Artifact) for artifact in manifest.artifacts):
        raise ValueError("manifest entries must be Artifact objects")

    names = [artifact.name for artifact in manifest.artifacts]
    for name in names:
        if not isinstance(name, str) or _SAFE_ARTIFACT_NAME.fullmatch(name) is None:
            raise ValueError(f"malformed artifact name: {name!r}")

    duplicate_names = sorted(name for name in set(names) if names.count(name) > 1)
    if duplicate_names:
        raise ValueError(f"duplicate artifact name: {duplicate_names[0]}")

    required = set(_REQUIRED_ARTIFACT_NAMES)
    unexpected = sorted(set(names) - required)
    if unexpected:
        raise ValueError(f"unexpected artifact name: {unexpected[0]}")

    missing = [name for name in _REQUIRED_ARTIFACT_NAMES if name not in names]
    if missing:
        raise ValueError(f"missing required artifact: {missing[0]}")


def validate_artifact_manifest(
    manifest: ArtifactManifest,
    *,
    accepted_plan: DraftLearningPlan | None = None,
) -> ArtifactManifest:
    """Validate content, cross-artifact IDs, and optional accepted-plan refs."""

    assert_complete_artifact_set(manifest)
    artifacts_by_name = {artifact.name: artifact for artifact in manifest.artifacts}

    for artifact in manifest.artifacts:
        _validate_artifact(artifact)

    practice_ids = artifacts_by_name["practice.ipynb"].related_exercise_ids
    solution_ids = artifacts_by_name["solution.ipynb"].related_exercise_ids
    if practice_ids != solution_ids:
        raise ValueError("practice and solution exercise IDs must match")

    if accepted_plan is not None:
        plan = require_accepted_plan(accepted_plan)
        _validate_plan_references(manifest, plan)

    return manifest


def _validate_artifact(artifact: Artifact) -> None:
    if not isinstance(artifact.kind, ArtifactKind):
        raise ValueError(f"artifact {artifact.name} has an invalid kind")
    expected_kind = (
        ArtifactKind.NOTEBOOK
        if artifact.name.endswith(".ipynb")
        else ArtifactKind.MARKDOWN
    )
    if artifact.kind is not expected_kind:
        raise ValueError(f"artifact {artifact.name} has the wrong kind")
    if not isinstance(artifact.content, str) or not artifact.content.strip():
        raise ValueError(f"empty artifact content: {artifact.name}")
    _reject_duplicate_references(artifact.related_unit_ids, "unit", artifact.name)
    _reject_duplicate_references(
        artifact.related_exercise_ids,
        "exercise",
        artifact.name,
    )


def _reject_duplicate_references(
    references: tuple[str, ...],
    reference_kind: str,
    artifact_name: str,
) -> None:
    if any(not isinstance(reference, str) or not reference for reference in references):
        raise ValueError(
            f"artifact {artifact_name} has malformed {reference_kind} IDs"
        )
    if len(references) != len(set(references)):
        raise ValueError(
            f"artifact {artifact_name} has duplicate {reference_kind} IDs"
        )


def _validate_plan_references(
    manifest: ArtifactManifest,
    accepted_plan: DraftLearningPlan,
) -> None:
    unit_ids = {unit.unit_id for unit in accepted_plan.units}
    exercise_ids = {
        exercise.exercise_id for exercise in accepted_plan.exercises
    }
    for artifact in manifest.artifacts:
        unknown_units = sorted(set(artifact.related_unit_ids) - unit_ids)
        if unknown_units:
            raise ValueError(
                f"artifact {artifact.name} references unknown unit ID: "
                f"{unknown_units[0]}"
            )
        unknown_exercises = sorted(
            set(artifact.related_exercise_ids) - exercise_ids
        )
        if unknown_exercises:
            raise ValueError(
                f"artifact {artifact.name} references unknown exercise ID: "
                f"{unknown_exercises[0]}"
            )
