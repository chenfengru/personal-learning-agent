"""Thin Streamlit UI for the deterministic local learning workflow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from learning_agent.artifacts import required_artifact_names
from learning_agent.package import write_learning_package
from learning_agent.planner import create_draft_plan
from learning_agent.review import accept_plan, is_plan_accepted
from learning_agent.schema import (
    CanonicalLearningInput,
    DraftLearningPlan,
    PreferredLanguage,
    SourceMaterial,
)

_MARKDOWN_PREVIEW_NAMES = ("learn.md", "mistakes.md", "summary.md")
_DEFAULT_OUTPUT_ROOT = "learning_outputs"
_DEFAULT_PACKAGE_NAME = "my_learning_package"


@dataclass(frozen=True, slots=True)
class OutputFileCheck:
    """Required-file check result for a generated package directory."""

    existing_files: tuple[str, ...]
    missing_files: tuple[str, ...]

    @property
    def has_all_required_files(self) -> bool:
        return not self.missing_files


def create_draft_from_raw(
    *,
    topic: str,
    time_budget: str,
    current_level: str,
    learning_goal: str,
    preferred_language: str = PreferredLanguage.BILINGUAL_ZH_EN.value,
    source_text: str | None = None,
) -> DraftLearningPlan:
    """Validate raw UI values and create a deterministic draft plan."""

    source_material = (
        SourceMaterial.inline_text(source_text)
        if source_text is not None and source_text.strip()
        else None
    )
    learner_input = CanonicalLearningInput.from_raw(
        topic=topic,
        time_budget=time_budget,
        current_level=current_level,
        learning_goal=learning_goal,
        preferred_language=preferred_language,
        source_material=source_material,
    )
    return create_draft_plan(learner_input)


def accept_draft_plan(draft_plan: DraftLearningPlan) -> DraftLearningPlan:
    """Accept a draft through the existing review transition."""

    return accept_plan(draft_plan)


def generate_package(
    accepted_plan: DraftLearningPlan,
    output_root: str | Path,
    package_name: str,
) -> Path:
    """Write a package through the accepted-plan-gated package writer."""

    return write_learning_package(accepted_plan, output_root, package_name)


def get_workflow_status(
    *,
    draft_plan: DraftLearningPlan | None,
    accepted_plan: DraftLearningPlan | None,
    output_path: str | Path | None,
    error_message: str | None,
) -> str:
    """Return the user-facing workflow state label in deterministic priority."""

    if error_message:
        return "Error state"
    if output_path is not None:
        return "Package generated"
    if is_plan_accepted(accepted_plan):
        return "Plan accepted"
    if draft_plan is not None:
        return "Draft plan ready for review"
    return "No draft plan yet"


def allowed_markdown_preview_names() -> tuple[str, ...]:
    """Return Markdown artifacts supported by the Streamlit preview."""

    return _MARKDOWN_PREVIEW_NAMES


def list_generated_files(package_path: str | Path) -> tuple[str, ...]:
    """Return generated file names in stable order for display."""

    package_directory = Path(package_path).resolve(strict=True)
    if not package_directory.is_dir():
        raise NotADirectoryError(f"not a package directory: {package_directory}")
    return tuple(
        path.name
        for path in sorted(package_directory.iterdir(), key=lambda item: item.name)
        if path.is_file()
    )


def check_required_output_files(package_path: str | Path) -> OutputFileCheck:
    """Check whether the generated package contains all required artifacts."""

    existing_files = list_generated_files(package_path)
    existing = set(existing_files)
    missing_files = tuple(
        name for name in required_artifact_names() if name not in existing
    )
    return OutputFileCheck(
        existing_files=existing_files,
        missing_files=missing_files,
    )


def format_generation_error(error: Exception) -> str:
    """Return a clear UI message for common package-generation failures."""

    detail = str(error)
    if isinstance(error, FileExistsError):
        return (
            "Package directory already exists and is not empty. "
            "Change the package name before regenerating."
        )
    if isinstance(error, ValueError):
        if "accepted" in detail:
            return "Accept the draft plan before generating a package."
        if "package_name" in detail:
            return (
                "Package name is unsafe. Use only letters, numbers, dots, "
                "underscores, or hyphens."
            )
        if "escape" in detail or "output root" in detail:
            return f"Output path is invalid. Details: {detail}"
    if isinstance(error, OSError):
        return f"File writing failed. Details: {detail}"
    return f"Package generation failed. Details: {detail}"


def read_markdown_preview(package_path: str | Path, artifact_name: str) -> str:
    """Read one allowed Markdown artifact from a completed package."""

    if artifact_name not in allowed_markdown_preview_names():
        raise ValueError("Markdown preview supports only required Markdown artifacts")
    package_directory = Path(package_path).resolve(strict=True)
    artifact_path = (package_directory / artifact_name).resolve(strict=True)
    if artifact_path.parent != package_directory:
        raise ValueError("Markdown preview path must remain inside the package")
    return artifact_path.read_text(encoding="utf-8")


def main() -> None:
    """Render the local Streamlit application."""

    import streamlit as st

    st.set_page_config(page_title="Personal Learning Agent", layout="wide")
    _initialize_session_state(st.session_state)

    st.title("Personal Learning Agent")
    _render_workflow_status_panel(st)
    _render_input_section(st)
    _render_draft_section(st)
    _render_acceptance_section(st)
    _render_generation_section(st)
    _render_output_section(st)


def _initialize_session_state(state: Any) -> None:
    defaults = {
        "draft_plan": None,
        "accepted_plan": None,
        "output_path": None,
        "error_message": None,
    }
    for key, value in defaults.items():
        if key not in state:
            state[key] = value


def _render_input_section(st: Any) -> None:
    st.header("Section 1: Learning Input")
    with st.form("learning_input"):
        topic = st.text_input("Topic", key="raw_topic")
        time_budget = st.text_input(
            "Time budget",
            value="60 minutes",
            key="raw_time_budget",
        )
        current_level = st.selectbox(
            "Current level",
            ("beginner", "intermediate", "advanced"),
            key="raw_current_level",
        )
        learning_goal = st.text_area("Learning goal", key="raw_learning_goal")
        preferred_language = st.selectbox(
            "Preferred language",
            ("bilingual_zh_en", "zh", "en"),
            key="raw_preferred_language",
        )
        source_text = st.text_area(
            "Optional source material (inline text)",
            key="raw_source_text",
        )
        submitted = st.form_submit_button("Generate draft plan")

    if submitted:
        try:
            draft_plan = create_draft_from_raw(
                topic=topic,
                time_budget=time_budget,
                current_level=current_level,
                learning_goal=learning_goal,
                preferred_language=preferred_language,
                source_text=source_text,
            )
        except (OSError, TypeError, ValueError) as error:
            st.session_state.error_message = f"Input validation failed: {error}"
            st.error(st.session_state.error_message)
        else:
            st.session_state.draft_plan = draft_plan
            st.session_state.accepted_plan = None
            st.session_state.output_path = None
            st.session_state.error_message = None
            st.success("Draft plan created. Review it before acceptance.")
            st.rerun()


def _render_workflow_status_panel(st: Any) -> None:
    st.header("Workflow status")
    status = get_workflow_status(
        draft_plan=st.session_state.draft_plan,
        accepted_plan=st.session_state.accepted_plan,
        output_path=st.session_state.output_path,
        error_message=st.session_state.error_message,
    )
    if status == "Error state":
        st.error(st.session_state.error_message)
    elif status == "Package generated":
        st.success("Package generated")
    elif status == "Plan accepted":
        st.success("Plan accepted")
    elif status == "Draft plan ready for review":
        st.info("Draft plan ready for review")
    else:
        st.info("No draft plan yet")


def _render_draft_section(st: Any) -> None:
    st.header("Section 2: Draft Plan Review")
    draft_plan = st.session_state.draft_plan
    if draft_plan is None:
        st.info("Submit valid learning input to create a draft plan.")
        return

    request = draft_plan.learner_request
    st.write(
        {
            "topic": request.topic,
            "learning_goal": request.learning_goal,
            "current_level": request.current_level.value,
            "time_budget_minutes": request.time_budget_minutes,
            "preferred_language": request.preferred_language.value,
            "review_status": draft_plan.review_status.value,
        }
    )
    for unit in draft_plan.units:
        with st.expander(
            f"{unit.unit_id} — {unit.title} ({unit.allocated_minutes} minutes)",
            expanded=True,
        ):
            st.markdown(f"**Objective:** {unit.objective}")
            st.markdown(f"**Completion check:** {unit.completion_check}")
            exercises = tuple(
                exercise
                for exercise in draft_plan.exercises
                if exercise.unit_id == unit.unit_id
            )
            for exercise in exercises:
                st.markdown(
                    f"**{exercise.exercise_id} — {exercise.title}:** "
                    f"{exercise.instruction}"
                )


def _render_acceptance_section(st: Any) -> None:
    st.header("Section 3: Accept Plan")
    draft_plan = st.session_state.draft_plan
    accepted_plan = st.session_state.accepted_plan
    if accepted_plan is not None:
        st.success("The current plan is accepted and eligible for generation.")
        return
    if draft_plan is None:
        st.info("Create and review a draft before accepting it.")
        return
    if st.button("Accept plan", type="primary"):
        try:
            st.session_state.accepted_plan = accept_draft_plan(draft_plan)
        except (TypeError, ValueError) as error:
            st.session_state.error_message = f"Plan acceptance failed: {error}"
            st.error(st.session_state.error_message)
        else:
            st.success("Plan accepted. Package generation is now available.")
            st.session_state.error_message = None
            st.rerun()


def _render_generation_section(st: Any) -> None:
    st.header("Section 4: Generate Package")
    accepted_plan = st.session_state.accepted_plan
    if not is_plan_accepted(accepted_plan):
        st.info("Accept the draft plan before generating a package.")
        return

    output_root = st.text_input(
        "Local output root",
        value=_DEFAULT_OUTPUT_ROOT,
        key="output_root",
    )
    package_name = st.text_input(
        "Package name",
        value=_DEFAULT_PACKAGE_NAME,
        key="package_name",
        help=(
            "Change the package name before regenerating. Existing non-empty "
            "directories are not overwritten by default."
        ),
    )
    st.caption(
        "Change the package name before regenerating; existing non-empty "
        "directories are not overwritten by default."
    )
    if st.button("Generate learning package", type="primary"):
        try:
            output_path = generate_package(
                accepted_plan,
                output_root,
                package_name,
            )
        except (OSError, TypeError, ValueError) as error:
            st.session_state.error_message = format_generation_error(error)
            st.error(st.session_state.error_message)
        else:
            st.session_state.output_path = output_path
            st.session_state.error_message = None
            st.success(f"Learning package generated at: {output_path}")
            st.rerun()


def _render_output_section(st: Any) -> None:
    st.header("Section 5: Output Preview")
    output_path = st.session_state.output_path
    if output_path is None:
        st.info("Generate a package to view its output path and Markdown files.")
        return

    st.write("Generated package path:")
    st.code(str(output_path))
    try:
        file_check = check_required_output_files(output_path)
    except OSError as error:
        st.error(f"Output file check failed: {error}")
        return

    if file_check.has_all_required_files:
        st.success("All five required files are present.")
    else:
        st.error(
            "Missing required files: " + ", ".join(file_check.missing_files)
        )

    st.write("Generated files:")
    for filename in file_check.existing_files:
        st.write(f"- {filename}")

    st.write("Notebook files:")
    for filename in ("practice.ipynb", "solution.ipynb"):
        notebook_path = Path(output_path) / filename
        if notebook_path.exists():
            st.write(f"- {filename}: `{notebook_path}`")
    st.caption(
        "Notebook files can be opened in Jupyter, VS Code, or PyCharm. "
        "Notebook rendering is intentionally out of scope for this milestone."
    )

    artifact_name = st.selectbox(
        "Preview Markdown artifact",
        allowed_markdown_preview_names(),
    )
    try:
        content = read_markdown_preview(output_path, artifact_name)
    except (OSError, ValueError) as error:
        st.error(f"Preview failed: {error}")
    else:
        st.markdown(content)


if __name__ == "__main__":
    main()
