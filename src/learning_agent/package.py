"""Validated assembly and transactional filesystem writing for packages."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from learning_agent.artifacts import (
    ArtifactManifest,
    required_artifact_names,
    validate_artifact_manifest,
)
from learning_agent.generators.markdown import generate_markdown_artifacts
from learning_agent.generators.notebook import generate_notebook_artifacts
from learning_agent.review import require_accepted_plan
from learning_agent.schema import DraftLearningPlan

_SAFE_PACKAGE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def validate_package_name(package_name: str) -> str:
    """Return a safe package directory name or raise a validation error."""

    if (
        not isinstance(package_name, str)
        or not package_name
        or package_name in {".", ".."}
        or _SAFE_PACKAGE_NAME.fullmatch(package_name) is None
    ):
        raise ValueError(
            "package_name must be a safe relative directory name using only "
            "letters, numbers, dots, underscores, or hyphens"
        )
    return package_name


def build_learning_package_artifacts(
    plan: DraftLearningPlan,
) -> ArtifactManifest:
    """Generate and validate all five artifacts entirely in memory."""

    accepted_plan = require_accepted_plan(plan)
    generated = (
        *generate_markdown_artifacts(accepted_plan),
        *generate_notebook_artifacts(accepted_plan),
    )
    artifacts_by_name = {artifact.name: artifact for artifact in generated}
    manifest = ArtifactManifest(
        artifacts=tuple(
            artifacts_by_name[name] for name in required_artifact_names()
        )
    )
    return validate_artifact_manifest(manifest, accepted_plan=accepted_plan)


def write_learning_package(
    plan: DraftLearningPlan,
    output_root: str | Path,
    package_name: str,
) -> Path:
    """Validate, stage, and atomically commit one complete learning package."""

    accepted_plan = require_accepted_plan(plan)
    safe_name = validate_package_name(package_name)
    root = Path(output_root).expanduser().resolve(strict=False)
    final_path = root / safe_name
    resolved_final = final_path.resolve(strict=False)
    if resolved_final == root or root not in resolved_final.parents:
        raise ValueError("package path would escape the selected output root")

    if final_path.exists():
        if not final_path.is_dir() or any(final_path.iterdir()):
            raise FileExistsError(
                "existing non-empty package directory will not be overwritten"
            )

    manifest = build_learning_package_artifacts(accepted_plan)
    staging_path = root / f".{safe_name}.staging"
    resolved_staging = staging_path.resolve(strict=False)
    if resolved_staging == root or root not in resolved_staging.parents:
        raise ValueError("staging path would escape the selected output root")
    if staging_path.exists():
        raise FileExistsError(f"staging path already exists: {staging_path}")

    root.mkdir(parents=True, exist_ok=True)
    staging_path.mkdir()
    try:
        for artifact in manifest.artifacts:
            artifact_path = staging_path / artifact.name
            artifact_path.write_text(artifact.content, encoding="utf-8")

        if final_path.exists():
            final_path.rmdir()
        staging_path.rename(final_path)
    except Exception:
        if staging_path.exists():
            shutil.rmtree(staging_path)
        raise

    return final_path
