# personal-learning-agent

`personal-learning-agent` is a local Python project for producing a
reviewed learning package from a small, explicit input contract.

## Project status

**Implementation Milestone 9A — curated content templates.** Typed canonical
input validation, deterministic planning, human review transitions, artifact
contracts, pure generators, transactional package writing, and a thin local
Streamlit interface are implemented with focused tests. The app now enriches
supported topics with curated deterministic content templates, starting with
RAG. The Streamlit UI shows workflow status, generation blockers, required
output-file checks, notebook path guidance, and Markdown previews. No CLI or
external model integration has been implemented.

The current sources of truth are:

- [`AGENTS.md`](AGENTS.md) for project working rules;
- [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) for the MVP contract;
- [`docs/WORKFLOW.md`](docs/WORKFLOW.md) for workflow states and transitions;
- [`docs/FRONTEND_SPEC.md`](docs/FRONTEND_SPEC.md) for the planned local
  Streamlit frontend boundary;
- [`docs/UI_WORKFLOW.md`](docs/UI_WORKFLOW.md) for planned screen states and the
  human-review UX;
- [`docs/CONTENT_TEMPLATES.md`](docs/CONTENT_TEMPLATES.md) for deterministic
  curated content-template behavior;
- [`DECISIONS.md`](DECISIONS.md) for accepted architecture decisions;
- [`SKILLS_REUSE_PLAN.md`](SKILLS_REUSE_PLAN.md) for accepted skill-reuse
  boundaries.

## MVP contract

The MVP accepts:

- `topic` (required);
- `time_budget` (required);
- `current_level` (required: beginner, intermediate, or advanced);
- `learning_goal` (required);
- `preferred_language` (optional; defaults to bilingual Chinese-English);
- `source_material` (optional text or local file path).

It follows a human-reviewed workflow:

1. validate and normalize input;
2. create a deterministic draft plan;
3. let the user accept or revise that plan;
4. generate a final package only from the accepted or updated plan.

The package contains exactly these required artifacts:

- `learn.md`;
- `practice.ipynb`;
- `solution.ipynb`;
- `mistakes.md`;
- `summary.md`.

## Deterministic boundary

For the same canonical input, accepted plan, templates, and generator version,
the MVP produces the same ordered plan and artifact contents. It uses explicit
rules and local templates, not model inference.

Without supplied source material, the MVP can deterministically organize a
topic, schedule, exercises, review prompts, and learner-facing structure. It
must not pretend to possess verified topic-specific facts. Source-grounded
details may be derived only from validated user-provided material under rules
defined in the specification.

## Explicit non-goals

The first MVP will not include OpenAI API, DeepSeek API, other hosted model
calls, LangChain, LangGraph, embeddings, vector databases, retrieval systems,
autonomous agents, or agent memory. It will not generate the final package
before human plan review.

## Current implementation

- trims and validates required `topic` and `learning_goal` values;
- normalizes supported learner levels and language values case-insensitively;
- normalizes supported duration strings or structured durations to positive
  integer minutes;
- defaults the language to `bilingual_zh_en`;
- defaults absent source material to source kind `none`;
- supports explicitly tagged inline text and local UTF-8 `.md` or `.txt`
  source files;
- creates 2, 3, or 4 ordered draft learning units based on the time budget,
  capped by available minutes so every allocation remains positive;
- allocates the full time budget evenly, assigning remainder minutes by stable
  unit order;
- creates stable unit and exercise IDs with one exercise per unit;
- returns immutable draft plans with deterministic JSON serialization and no
  timestamps, random IDs, network calls, or filesystem output;
- accepts or rejects draft plans through explicit deterministic transitions;
- supports safe draft revisions to unit objectives, completion checks, minute
  allocations, and exercise titles or prompts while preserving stable IDs;
- rejects invalid allocations, duplicate revision IDs, unknown IDs, and review
  transitions from non-draft plans;
- provides an accepted-plan guard for future generator boundaries;
- defines the exact five-name artifact contract and Markdown/notebook kinds;
- validates complete manifests, non-empty placeholder content, safe names, and
  duplicate or unexpected artifacts;
- validates practice/solution exercise alignment and optional unit/exercise
  references against an accepted plan without writing files;
- generates deterministic `learn.md`, `mistakes.md`, and `summary.md` artifact
  objects from accepted plans only;
- keeps unsupported-topic Markdown content plan-derived, ordered, and free of
  unsourced topic-specific factual claims;
- enriches supported topics through curated deterministic content templates,
  starting with RAG aliases such as `RAG`, `Retrieval-Augmented Generation`,
  `retrieval augmented generation`, and `rag basics`;
- adds RAG-specific sections for overview, core concepts, pipeline, mini
  practice, mistakes, recap, review checklist, and next steps without adding
  model calls or retrieval infrastructure;
- generates deterministic `practice.ipynb` and `solution.ipynb` artifact
  objects from accepted plans only;
- preserves identical exercise IDs and ordering across both notebooks while
  keeping worked guidance out of the practice notebook;
- emits canonical nbformat 4.5 JSON with stable cell IDs, deterministic
  metadata, and no execution counts, timestamps, or random IDs;
- validates notebooks in memory with `nbformat`;
- assembles and validates all five artifacts before any package write begins;
- writes the complete package through a sibling staging directory and commits
  it only after every UTF-8 write succeeds;
- rejects unsafe or escaping paths, stale staging directories, and existing
  non-empty package directories;
- produces identical file contents for identical accepted plans;
- provides a local Streamlit input form, deterministic draft preview, explicit
  acceptance action, accepted-plan-only package generation, output path, and
  selectable Markdown preview;
- shows a workflow status panel for no-draft, draft-ready, accepted, generated,
  and error states;
- reports common package-generation blockers such as unaccepted plans, unsafe
  package names, invalid output paths, existing non-empty directories, and file
  write failures;
- checks that all five required package files exist after generation and shows
  notebook file paths for opening in Jupyter, VS Code, or PyCharm.

## Run the local UI

Install the project and its declared dependencies from the repository root:

```bash
python3 -m pip install -e .
```

Start the Streamlit app:

```bash
streamlit run src/learning_agent/app.py
```

The verified launch starts the local app at `http://localhost:8501`. Generated
packages use `learning_outputs/` by default; that directory is ignored by Git.

## Testing

From the repository root, run:

```bash
python3 -m pytest
```

Verified on 2026-07-13 with Python 3.10.11 and pytest 9.0.1: 168 tests passed in
0.62 seconds.

The Streamlit workflow was also exercised locally through input, draft review,
explicit acceptance, package generation, and Markdown preview. It generated
exactly `learn.md`, `practice.ipynb`, `solution.ipynb`, `mistakes.md`, and
`summary.md`, confirmed the required-file checklist, and showed the notebook
paths without rendering notebooks inside Streamlit.

A RAG package was also generated through the Streamlit workflow. The generated
`learn.md` included curated sections and terms such as `Overview`, `chunking`,
`embeddings`, `retriever`, and `evaluation`, confirming it is no longer only
the generic `Foundations` / `Practice and review` structure for supported RAG
topics.
