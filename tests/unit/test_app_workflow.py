from pathlib import Path

import pytest

from learning_agent.app import (
    accept_draft_plan,
    create_draft_from_raw,
    generate_package,
    read_markdown_preview,
)
from learning_agent.artifacts import required_artifact_names
from learning_agent.schema import ReviewStatus


def make_draft():
    return create_draft_from_raw(
        topic="PyTorch autograd",
        time_budget="2 hours",
        current_level="beginner",
        learning_goal="interview preparation",
    )


def test_create_draft_from_raw_validates_and_plans() -> None:
    draft = make_draft()

    assert draft.review_status is ReviewStatus.DRAFT
    assert draft.learner_request.topic == "PyTorch autograd"
    assert draft.learner_request.time_budget_minutes == 120


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("topic", "  ", "topic"),
        ("time_budget", "soon", "time_budget"),
        ("current_level", "expert", "current_level"),
        ("learning_goal", "", "learning_goal"),
    ],
)
def test_create_draft_from_raw_reports_backend_validation_errors(
    field: str,
    value: str,
    message: str,
) -> None:
    arguments = {
        "topic": "PyTorch autograd",
        "time_budget": "2 hours",
        "current_level": "beginner",
        "learning_goal": "interview preparation",
    }
    arguments[field] = value

    with pytest.raises(ValueError, match=message):
        create_draft_from_raw(**arguments)


def test_accept_draft_plan_uses_review_gate() -> None:
    accepted = accept_draft_plan(make_draft())

    assert accepted.review_status is ReviewStatus.ACCEPTED


def test_generate_package_rejects_draft(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="accepted"):
        generate_package(make_draft(), tmp_path, "lesson")

    assert not (tmp_path / "lesson").exists()


def test_generate_package_writes_only_from_accepted_plan(tmp_path: Path) -> None:
    accepted = accept_draft_plan(make_draft())

    package_path = generate_package(accepted, tmp_path, "lesson")

    assert package_path == tmp_path / "lesson"
    assert tuple(sorted(path.name for path in package_path.iterdir())) == tuple(
        sorted(required_artifact_names())
    )


def test_read_markdown_preview_reads_generated_markdown(tmp_path: Path) -> None:
    package_path = generate_package(
        accept_draft_plan(make_draft()),
        tmp_path,
        "lesson",
    )

    preview = read_markdown_preview(package_path, "learn.md")

    assert "PyTorch autograd" in preview


@pytest.mark.parametrize(
    "artifact_name",
    ["practice.ipynb", "solution.ipynb", "../learn.md", "unknown.md"],
)
def test_read_markdown_preview_rejects_unsupported_names(
    tmp_path: Path,
    artifact_name: str,
) -> None:
    package_path = generate_package(
        accept_draft_plan(make_draft()),
        tmp_path,
        "lesson",
    )

    with pytest.raises(ValueError, match="Markdown preview"):
        read_markdown_preview(package_path, artifact_name)
