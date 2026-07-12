# Frontend MVP Specification

## 1. Status

- Milestone: 8A — frontend scope and UX specification.
- Document status: draft for human review.
- Frontend implementation status: not implemented.
- Recommended frontend: Streamlit running locally.

This document defines the next implementation boundary. It does not authorize
frontend code, new backend services, or changes to deterministic contracts.

## 2. Direction change

The earlier direction considered a minimal CLI as the first user-facing layer.
The project is moving to a frontend-first local MVP because reviewing and
revising an ordered learning plan is easier when the learner can see the input,
time allocation, objectives, completion checks, and exercises together. A
small UI also makes the required human approval step visible instead of hiding
it in a command sequence.

Streamlit is recommended because it can call the existing Python modules
directly in one local process. This preserves current module boundaries and
avoids introducing an API server or separate JavaScript application before
either is needed.

Frontend-first does not change the backend source of truth. Validation,
planning, review transitions, artifact validation, generation, and package
writing remain owned by the existing Python modules.

## 3. Frontend MVP scope

The frontend MVP will provide one local Streamlit application that allows a
learner to:

1. enter the canonical learner-request fields;
2. receive field-specific validation feedback;
3. generate and inspect a deterministic draft plan;
4. revise only fields supported by the review layer;
5. explicitly accept the current valid plan;
6. generate the complete five-file package from the accepted plan;
7. see the output directory and preview generated artifacts.

The application will run locally and call repository modules in-process. It
will not require a network connection, account, database, or model credential.

## 4. Existing backend integration

The frontend is an orchestration and presentation layer. It must call these
existing modules rather than reproduce their rules:

| Responsibility | Existing module | Frontend use |
| --- | --- | --- |
| Input normalization and validation | `learning_agent.schema` | Construct `CanonicalLearningInput` and display validation errors. |
| Draft planning | `learning_agent.planner` | Call `create_draft_plan()` after successful validation. |
| Review transitions and revisions | `learning_agent.review` | Build supported revisions, call `revise_plan()` or `accept_plan()`, and check accepted state. |
| Artifact contract validation | `learning_agent.artifacts` | Use the required names for preview and rely on manifest validation during assembly. |
| Markdown and notebook generation | `learning_agent.generators` | Indirectly invoked by package assembly, not reimplemented in callbacks. |
| Package assembly and safe writing | `learning_agent.package` | Call `write_learning_package()` only with an accepted plan. |

Streamlit-specific state, widgets, messages, and preview formatting remain in
the future frontend module. Domain objects and deterministic rules remain in
the backend modules.

## 5. UI screens and states

The first frontend may be one Streamlit page whose visible sections change
with workflow state. Its logical screens are defined below.

### 5.1 Input screen

Inputs:

- `topic`: required text input;
- `time_budget`: required text input;
- `current_level`: required selection from `beginner`, `intermediate`, and
  `advanced`;
- `learning_goal`: required text area;
- `preferred_language`: optional selection defaulting to `bilingual_zh_en`;
- `source_material`: optional inline text or local file upload/path input, with
  the input mode selected explicitly.

Primary action: **Generate draft plan**.

Behavior:

- construct `CanonicalLearningInput` through `learning_agent.schema`;
- show field-specific errors without creating a plan;
- on success, call `create_draft_plan()` and move to draft review;
- do not generate artifacts or create an output directory.

### 5.2 Draft plan review screen

Display:

- normalized learner request;
- plan version and `draft` review status;
- ordered units with stable IDs, titles, minutes, objectives, and completion
  checks;
- ordered exercises with stable IDs and associated unit IDs;
- allocated-minute total compared with the requested budget.

Actions:

- **Revise plan** opens the supported revision controls;
- **Accept plan** calls `accept_plan()`;
- **Start over** clears the in-memory draft and returns to input.

The screen must not expose a generate-package action for a draft plan.

### 5.3 Plan revision and acceptance screen

The UI may edit only fields supported by `learning_agent.review`:

- unit objective;
- unit completion check;
- exercise title or prompt;
- unit minute allocations when every allocation is positive and the total
  remains equal to `time_budget_minutes`.

Stable unit and exercise IDs are read-only. Units and exercises cannot be
added, removed, duplicated, or reordered in this MVP.

Actions:

- **Apply revisions** constructs the supported revision schema and calls
  `revise_plan()`;
- validation errors keep the plan in draft review and identify the invalid
  field or invariant;
- **Accept current plan** calls `accept_plan()` only after the current revision
  is valid;
- any edit after acceptance invalidates the UI's accepted-plan state and
  requires a new explicit acceptance.

### 5.4 Package generation screen

This screen is available only when the stored plan has `accepted` status.

Inputs:

- local output root;
- safe package name.

Primary action: **Generate learning package**.

Behavior:

- call `write_learning_package()` with the accepted plan;
- rely on existing package-name, output-path, overwrite, manifest, notebook,
  and staging validation;
- disable repeat submission while synchronous generation is running;
- report failure without claiming a completed package;
- move to output preview only after the package writer succeeds.

### 5.5 Output preview screen

Display:

- resolved package output path;
- confirmation that exactly five required files were generated;
- files in contract order: `learn.md`, `practice.ipynb`, `solution.ipynb`,
  `mistakes.md`, and `summary.md`;
- read-only Markdown previews for the three Markdown artifacts;
- read-only notebook summaries for the notebooks, including exercise IDs and
  cell counts rather than executing code.

The preview reads only from the package returned by the writer. It does not
edit generated files or execute notebook cells.

## 6. State ownership and review gate

Future Streamlit session state should hold, at most:

- raw widget values;
- the current validated `CanonicalLearningInput`;
- the current draft or accepted plan object;
- validation or generation error messages;
- the successfully generated package path.

Available actions must derive from the plan's backend `review_status`, not an
independent boolean such as `user_clicked_accept`. A refresh or Streamlit rerun
must never promote a draft automatically.

Required gate:

```text
valid input -> draft plan -> explicit accept -> package generation
```

Invalid revisions remain draft. Draft and rejected plans must fail generation
even if a frontend control is incorrectly enabled; the backend accepted-plan
guard remains the final enforcement point.

## 7. Deterministic and local behavior

- The same canonical input and planner version produce the same draft.
- The frontend does not inject timestamps, random IDs, network data, or hidden
  defaults into backend inputs.
- Widget display and revision payloads follow stable plan order.
- The frontend does not make planning decisions or generate artifact content.
- Package output continues to use existing validation and staging behavior.
- Streamlit reruns affect presentation only; they do not alter plan or artifact
  content without an explicit user action.

## 8. Error behavior

| Failure | UI behavior |
| --- | --- |
| Invalid learner input | Keep inputs populated and show actionable field errors. |
| Planner failure | Show the error and create no reviewable draft. |
| Invalid revision | Preserve the current draft and show the violated invariant. |
| Draft or rejected plan reaches generation | Refuse generation and return to review. |
| Unsafe or occupied output destination | Show the package-layer error and write no successful package. |
| Artifact validation or filesystem failure | Show failure, retain the accepted plan for retry, and do not show output completion. |

Errors must not trigger fallback APIs, retrieval, silent plan changes, or
partial-success messages.

## 9. Frontend non-goals

The frontend MVP does not include:

- FastAPI or another HTTP API server;
- React, Next.js, or a separately built frontend;
- authentication, accounts, roles, or multi-user sessions;
- a database, persistent history, learner profiles, or cloud storage;
- deployment, containers, hosting, telemetry, or analytics;
- OpenAI API, DeepSeek API, or other hosted model calls;
- LangChain, LangGraph, autonomous agents, tool loops, or agent memory;
- embeddings, vector databases, retrieval, or web browsing;
- Obsidian export;
- notebook execution or an embedded notebook editor;
- automatic plan acceptance;
- a CLI as the primary MVP interface.

## 10. Acceptance criteria for a later implementation milestone

Frontend implementation will be complete only when focused tests verify that:

- valid form input reaches the existing canonical schema and planner;
- invalid input cannot create a draft;
- a draft is displayed in stable order;
- supported revisions use the existing review layer;
- package generation is unavailable before explicit acceptance;
- backend guards reject any draft that reaches generation;
- accepted plans generate exactly five files through the existing writer;
- output paths and previews appear only after successful generation;
- repeated runs preserve deterministic backend results;
- no prohibited API, framework, database, retrieval, or agent dependency is
  introduced.

