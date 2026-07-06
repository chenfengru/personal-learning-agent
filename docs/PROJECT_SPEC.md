# Personal Learning Agent — MVP Project Specification

## 1. Status

- Milestone: specification and deterministic-workflow design.
- Document status: draft for human review.
- Implementation status: no core Python application code exists.

This document defines the contract to be implemented after the specification
milestone is accepted.

## 2. MVP objective

Given validated learner input, create a deterministic draft learning plan,
pause for human review or revision, and then generate one internally consistent
learning package from the accepted or updated plan.

The MVP establishes contracts and reproducibility. It is not an autonomous
teacher and does not use probabilistic generation.

## 3. Input contract

### 3.1 Fields

| Field | Required | Canonical type | Rules |
| --- | --- | --- | --- |
| `topic` | Yes | non-empty string | Trim surrounding whitespace; reject blank input. Preserve meaningful casing and characters. |
| `time_budget` | Yes | structured duration | Accept a non-empty duration string or structured duration at the boundary; normalize to a positive integer number of minutes. Reject zero, negative, ambiguous, or unsupported values. |
| `current_level` | Yes | enum | One of `beginner`, `intermediate`, or `advanced`; normalize case before validation. |
| `learning_goal` | Yes | non-empty string | Trim surrounding whitespace; reject blank input. |
| `preferred_language` | No | enum-like string | Default `bilingual_zh_en` (bilingual Chinese-English). Initial supported values are `bilingual_zh_en`, `zh`, and `en`. |
| `source_material` | No | tagged text or local file path | Either inline text or one readable local file path, never an untagged ambiguous value. Empty material normalizes to absent. |

### 3.2 Canonical input

Before planning, validation produces one canonical input object containing:

- normalized strings;
- `time_budget_minutes` as a positive integer;
- a validated level and language value;
- source kind (`inline_text`, `file_path`, or `none`);
- normalized source content when material is present.

The canonical input must not contain a current timestamp, random ID, machine-
specific absolute output path, or other value that changes repeat results.

### 3.3 Source-material rules

- Source material is optional for the first MVP.
- A file path must exist, refer to a regular readable file, and use a supported
  text format defined during implementation. Unsupported or unreadable files
  fail validation; they do not silently become empty input.
- Source material is local input, not permission to perform web retrieval.
- Derived details must remain traceable to stable source sections or excerpts.
- When no source is supplied, templates may organize the topic and learning
  process but must not invent factual claims, citations, or claims of mastery.

## 4. Draft-plan contract

The deterministic planner consumes only canonical input. It produces an
ordered draft plan with:

- the normalized learner request;
- deterministic plan version;
- ordered learning units with stable IDs such as `unit-001`;
- a positive minute allocation for each unit whose sum equals the canonical
  time budget;
- an objective and completion check for each unit;
- ordered exercises with stable IDs such as `exercise-001`;
- source references when source material is present;
- an explicit `draft` review status.

Planning rules must be explicit. Rounding uses a documented fixed rule, with
any remaining minutes assigned by stable unit order. No clock, randomness,
network result, or filesystem enumeration order may affect the plan.

For identical canonical input and planner version, serialized draft plans must
be identical.

## 5. Human review contract

After draft creation, the workflow stops. The user can:

- accept the draft unchanged;
- revise supported plan fields, after which the revised plan is revalidated;
- reject the draft, producing no learning package.

An accepted or valid updated plan records an `accepted` status and becomes the
sole input to generation. Acceptance metadata used for reproducibility must not
include volatile values in generated artifact content.

The generator must reject plans in `draft`, `invalid`, or `rejected` state.

## 6. Output contract

Successful generation writes one package directory containing exactly these
required artifacts:

| Artifact | Required content |
| --- | --- |
| `learn.md` | Learning goal, ordered units, objectives, explanations or source-grounded study prompts, stable unit IDs, and completion checks. |
| `practice.ipynb` | Valid notebook with learner-facing exercises in plan order, stable exercise IDs, instructions, and no worked solutions. |
| `solution.ipynb` | Valid notebook with the same exercise IDs and order plus corresponding worked solutions or deterministic evaluation guidance. |
| `mistakes.md` | Mistakes tied to unit or exercise IDs, observable symptoms, correction guidance, and reflection prompts. |
| `summary.md` | Concise objectives, unit recap, review checklist, and next steps derived from the accepted plan. |

### 6.1 Cross-artifact invariants

- Every accepted-plan unit appears in `learn.md` and `summary.md` in plan order.
- Every planned exercise appears once in each notebook with the same ID and
  order.
- `practice.ipynb` does not expose solution content.
- `mistakes.md` references only IDs present in the accepted plan.
- Generators do not add or remove plan items.
- Markdown uses UTF-8. Notebooks conform to a fixed supported `nbformat`
  version selected during implementation and have deterministic cell order and
  metadata.

### 6.2 Filesystem behavior

- Validate the complete plan and all in-memory artifacts before writing.
- Reject unsafe package names and paths that escape the selected output root.
- Do not overwrite an existing non-empty package directory by default.
- If any artifact fails validation, write no final package.
- Use a staging-and-commit strategy during implementation so a failed write
  does not present a partial package as successful.

## 7. Determinism definition

Output equality is defined for the same:

- canonical input;
- accepted plan;
- planner and generator versions;
- local templates;
- normalized source content, when present.

Under those conditions, plan serialization, filenames, artifact text, notebook
cells, and stable identifiers must be byte-for-byte identical. Volatile
timestamps, random UUIDs, execution counts, environment paths, and unordered
metadata are excluded from generated artifacts.

## 8. Planned module responsibilities

Implementation should introduce only the minimum modules needed for the active
milestone:

- schemas validate canonical inputs, plans, and artifact manifests;
- the planner is pure and creates the draft plan;
- generators are pure transformations from an accepted plan to artifact data;
- filesystem orchestration validates safe paths and commits the complete set.

This is a responsibility boundary, not permission to scaffold empty future
packages now.

## 9. Failure behavior

Failures must be explicit, structured, and actionable:

- invalid input: identify the field and violated rule;
- invalid source file: report missing, unreadable, or unsupported input;
- invalid revision: return to review without generating files;
- unaccepted plan: refuse final generation;
- artifact mismatch: identify the missing, duplicate, or misordered ID;
- unsafe or occupied output path: refuse to write;
- write failure: do not report success or leave a package marked complete.

No failure may trigger an external API, retrieval fallback, or silent content
omission.

## 10. Testing requirements for implementation

Implementation starts with focused failing tests. Required coverage includes:

- required, blank, invalid, and normalized input fields;
- supported time-budget forms and deterministic minute normalization;
- the default bilingual language and optional source material;
- repeat planner runs, stable ordering and IDs, and exact time allocation;
- acceptance, revision, rejection, and blocked unreviewed generation;
- all five required artifacts and no silent omission;
- valid notebook structure and deterministic metadata/cell ordering;
- one-to-one practice/solution exercise alignment;
- cross-artifact ID integrity;
- safe output paths, default no-overwrite behavior, and atomic package outcome;
- identical artifacts on repeated runs with identical inputs.

Tests use synthetic fixtures and temporary directories and make no external
service calls.

## 11. Explicit non-goals

The first MVP does not include:

- OpenAI API, DeepSeek API, or any hosted model API;
- LangChain, LangGraph, agent loops, tools, or agent memory;
- embeddings, vector databases, semantic search, or retrieval;
- web browsing, crawling, or remote source ingestion;
- adaptive personalization based on hidden history;
- autonomous plan acceptance;
- a GUI, deployment, accounts, telemetry, or persistent learner profiles.

## 12. Specification milestone acceptance criteria

This milestone is complete when:

- all six required documentation files exist and agree with `AGENTS.md`;
- inputs, canonicalization, plan state, outputs, and failures are defined;
- the human review gate and deterministic state transitions are explicit;
- prohibited technologies are not introduced;
- skill reuse remains proposed rather than silently performed;
- no core application code or future architecture scaffold has been added;
- a human accepts this specification or requests documented revisions.

