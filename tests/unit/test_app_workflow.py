from pathlib import Path

import pytest

from learning_agent.app import (
    accept_draft_plan,
    allowed_markdown_preview_names,
    check_required_output_files,
    create_draft_from_raw,
    format_generation_error,
    generate_package,
    get_workflow_status,
    list_generated_files,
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


def test_workflow_status_reports_no_draft() -> None:
    assert (
        get_workflow_status(
            draft_plan=None,
            accepted_plan=None,
            output_path=None,
            error_message=None,
        )
        == "No draft plan yet"
    )


def test_workflow_status_reports_draft_ready() -> None:
    assert (
        get_workflow_status(
            draft_plan=make_draft(),
            accepted_plan=None,
            output_path=None,
            error_message=None,
        )
        == "Draft plan ready for review"
    )


def test_workflow_status_reports_plan_accepted() -> None:
    accepted = accept_draft_plan(make_draft())

    assert (
        get_workflow_status(
            draft_plan=make_draft(),
            accepted_plan=accepted,
            output_path=None,
            error_message=None,
        )
        == "Plan accepted"
    )


def test_workflow_status_reports_package_generated(tmp_path: Path) -> None:
    accepted = accept_draft_plan(make_draft())
    package_path = generate_package(accepted, tmp_path, "lesson")

    assert (
        get_workflow_status(
            draft_plan=make_draft(),
            accepted_plan=accepted,
            output_path=package_path,
            error_message=None,
        )
        == "Package generated"
    )


def test_workflow_status_reports_error_state() -> None:
    assert (
        get_workflow_status(
            draft_plan=make_draft(),
            accepted_plan=None,
            output_path=None,
            error_message="Input validation failed",
        )
        == "Error state"
    )


def test_list_generated_files_returns_stable_sorted_names(tmp_path: Path) -> None:
    package_path = generate_package(
        accept_draft_plan(make_draft()),
        tmp_path,
        "lesson",
    )

    assert list_generated_files(package_path) == tuple(
        sorted(required_artifact_names())
    )


def test_required_output_file_checker_reports_complete_package(
    tmp_path: Path,
) -> None:
    package_path = generate_package(
        accept_draft_plan(make_draft()),
        tmp_path,
        "lesson",
    )

    result = check_required_output_files(package_path)

    assert result.existing_files == tuple(sorted(required_artifact_names()))
    assert result.missing_files == ()
    assert result.has_all_required_files


def test_required_output_file_checker_reports_missing_file(tmp_path: Path) -> None:
    package_path = generate_package(
        accept_draft_plan(make_draft()),
        tmp_path,
        "lesson",
    )
    (package_path / "summary.md").unlink()

    result = check_required_output_files(package_path)

    assert "summary.md" in result.missing_files
    assert not result.has_all_required_files


def test_allowed_markdown_preview_names_are_exact() -> None:
    assert allowed_markdown_preview_names() == (
        "learn.md",
        "mistakes.md",
        "summary.md",
    )


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            ValueError("plan must be accepted before generation"),
            "Accept the draft plan before generating a package.",
        ),
        (
            FileExistsError(
                "existing non-empty package directory will not be overwritten"
            ),
            "Package directory already exists and is not empty.",
        ),
        (
            ValueError("package_name must be a safe relative directory name"),
            "Package name is unsafe.",
        ),
        (
            ValueError("package path would escape the selected output root"),
            "Output path is invalid.",
        ),
        (
            OSError("simulated write failure"),
            "File writing failed.",
        ),
    ],
)
def test_format_generation_error_for_common_cases(
    error: Exception,
    expected: str,
) -> None:
    assert format_generation_error(error).startswith(expected)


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
