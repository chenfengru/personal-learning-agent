import inspect
from pathlib import Path

import nbformat
import pytest

import learning_agent.package as package_module
from learning_agent.artifacts import required_artifact_names
from learning_agent.package import (
    build_learning_package_artifacts,
    validate_package_name,
    write_learning_package,
)
from learning_agent.planner import create_draft_plan
from learning_agent.review import accept_plan, reject_plan
from learning_agent.schema import CanonicalLearningInput


def make_draft():
    learner_input = CanonicalLearningInput.from_raw(
        topic="图论 Graph theory",
        time_budget="2 hours",
        current_level="intermediate",
        learning_goal="Understand shortest-path algorithms",
    )
    return create_draft_plan(learner_input)


def make_accepted_plan():
    return accept_plan(make_draft())


def read_package(package_dir: Path) -> dict[str, bytes]:
    return {
        path.name: path.read_bytes()
        for path in sorted(package_dir.iterdir(), key=lambda item: item.name)
    }


def test_accepted_plan_writes_complete_package(tmp_path: Path) -> None:
    package_dir = write_learning_package(
        make_accepted_plan(),
        tmp_path,
        "graph-theory",
    )

    assert package_dir == tmp_path / "graph-theory"
    assert package_dir.is_dir()


def test_package_contains_exactly_five_required_files(tmp_path: Path) -> None:
    package_dir = write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    assert sorted(path.name for path in package_dir.iterdir()) == sorted(
        required_artifact_names()
    )


@pytest.mark.parametrize("filename", ["learn.md", "mistakes.md", "summary.md"])
def test_markdown_artifact_is_written_as_utf8_text(
    tmp_path: Path,
    filename: str,
) -> None:
    package_dir = write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    content = (package_dir / filename).read_text(encoding="utf-8")

    assert content
    assert "图论 Graph theory" in content or filename == "mistakes.md"


@pytest.mark.parametrize("filename", ["practice.ipynb", "solution.ipynb"])
def test_notebook_artifact_is_valid_json_notebook(
    tmp_path: Path,
    filename: str,
) -> None:
    package_dir = write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    notebook = nbformat.read(package_dir / filename, as_version=4)

    nbformat.validate(notebook)


def test_draft_plan_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="accepted"):
        write_learning_package(make_draft(), tmp_path, "lesson")

    assert not (tmp_path / "lesson").exists()


def test_rejected_plan_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="accepted"):
        write_learning_package(reject_plan(make_draft()), tmp_path, "lesson")

    assert not (tmp_path / "lesson").exists()


@pytest.mark.parametrize(
    "package_name",
    ["", ".", "..", "../escape", "bad/name", "/absolute", "has space", ".hidden"],
)
def test_unsafe_package_name_is_rejected(package_name: str) -> None:
    with pytest.raises(ValueError, match="package_name"):
        validate_package_name(package_name)


def test_output_path_escaping_through_symlink_is_rejected(tmp_path: Path) -> None:
    output_root = tmp_path / "output"
    outside = tmp_path / "outside"
    output_root.mkdir()
    outside.mkdir()
    (output_root / "lesson").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="escape"):
        write_learning_package(make_accepted_plan(), output_root, "lesson")


def test_existing_non_empty_package_is_not_overwritten(tmp_path: Path) -> None:
    package_dir = tmp_path / "lesson"
    package_dir.mkdir()
    existing = package_dir / "keep.txt"
    existing.write_text("do not overwrite", encoding="utf-8")

    with pytest.raises(FileExistsError, match="non-empty"):
        write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    assert existing.read_text(encoding="utf-8") == "do not overwrite"


def test_complete_manifest_validation_runs_before_commit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    original_validate = package_module.validate_artifact_manifest

    def recording_validate(manifest, *, accepted_plan=None):
        assert not (tmp_path / "lesson").exists()
        calls.append(tuple(artifact.name for artifact in manifest.artifacts))
        return original_validate(manifest, accepted_plan=accepted_plan)

    monkeypatch.setattr(package_module, "validate_artifact_manifest", recording_validate)

    write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    assert calls == [required_artifact_names()]


def test_validation_failure_writes_no_final_package(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_validation(*args, **kwargs):
        raise ValueError("simulated manifest failure")

    monkeypatch.setattr(package_module, "validate_artifact_manifest", fail_validation)

    with pytest.raises(ValueError, match="simulated manifest failure"):
        write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    assert not (tmp_path / "lesson").exists()
    assert not (tmp_path / ".lesson.staging").exists()


def test_write_failure_leaves_no_partial_final_package(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_write_text = Path.write_text

    def fail_on_summary(path: Path, data: str, **kwargs):
        if path.name == "summary.md":
            raise OSError("simulated write failure")
        return original_write_text(path, data, **kwargs)

    monkeypatch.setattr(Path, "write_text", fail_on_summary)

    with pytest.raises(OSError, match="simulated write failure"):
        write_learning_package(make_accepted_plan(), tmp_path, "lesson")

    assert not (tmp_path / "lesson").exists()
    assert not (tmp_path / ".lesson.staging").exists()


def test_repeated_writes_have_identical_file_contents(tmp_path: Path) -> None:
    plan = make_accepted_plan()
    first = write_learning_package(plan, tmp_path / "first", "lesson")
    second = write_learning_package(plan, tmp_path / "second", "lesson")

    assert read_package(first) == read_package(second)


def test_build_learning_package_artifacts_is_complete_and_in_memory() -> None:
    manifest = build_learning_package_artifacts(make_accepted_plan())

    assert tuple(artifact.name for artifact in manifest.artifacts) == (
        required_artifact_names()
    )


def test_package_layer_introduces_no_external_service_dependencies() -> None:
    source = inspect.getsource(package_module).lower()

    for forbidden in ("openai", "deepseek", "langchain", "langgraph", "retrieval"):
        assert forbidden not in source
