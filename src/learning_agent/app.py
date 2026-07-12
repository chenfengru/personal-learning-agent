"""Thin Streamlit UI for the deterministic local learning workflow."""

from __future__ import annotations

from pathlib import Path
from typing import Any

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


def read_markdown_preview(package_path: str | Path, artifact_name: str) -> str:
    """Read one allowed Markdown artifact from a completed package."""

    if artifact_name not in _MARKDOWN_PREVIEW_NAMES:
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
            st.error(f"Input validation failed: {error}")
        else:
            st.session_state.draft_plan = draft_plan
            st.session_state.accepted_plan = None
            st.session_state.output_path = None
            st.success("Draft plan created. Review it before acceptance.")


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
            st.error(f"Plan acceptance failed: {error}")
        else:
            st.success("Plan accepted. Package generation is now available.")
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
    )
    if st.button("Generate learning package", type="primary"):
        try:
            output_path = generate_package(
                accepted_plan,
                output_root,
                package_name,
            )
        except (OSError, TypeError, ValueError) as error:
            st.error(f"Package generation failed: {error}")
        else:
            st.session_state.output_path = output_path
            st.success(f"Learning package generated at: {output_path}")


def _render_output_section(st: Any) -> None:
    st.header("Section 5: Output Preview")
    output_path = st.session_state.output_path
    if output_path is None:
        st.info("Generate a package to view its output path and Markdown files.")
        return

    st.code(str(output_path))
    st.write("Generated files:")
    for path in sorted(Path(output_path).iterdir(), key=lambda item: item.name):
        st.write(f"- {path.name}")

    artifact_name = st.selectbox(
        "Preview Markdown artifact",
        _MARKDOWN_PREVIEW_NAMES,
    )
    try:
        content = read_markdown_preview(output_path, artifact_name)
    except (OSError, ValueError) as error:
        st.error(f"Preview failed: {error}")
    else:
        st.markdown(content)


if __name__ == "__main__":
    main()
