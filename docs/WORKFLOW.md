# Deterministic MVP Workflow

## Status

This is a workflow specification, not implemented behavior.

## State model

| State | Meaning | Allowed next states |
| --- | --- | --- |
| `input_received` | Raw fields have been supplied. | `input_invalid`, `input_valid` |
| `input_invalid` | One or more fields failed validation. | `input_received` |
| `input_valid` | Canonical input is complete. | `draft_plan` |
| `draft_plan` | A deterministic plan is ready for human review. | `draft_plan`, `accepted_plan`, `rejected` |
| `accepted_plan` | The user accepted the draft or a valid updated plan. | `generating` |
| `rejected` | The user declined the plan. | `input_received`, `draft_plan` |
| `generating` | Artifacts are being built and validated in staging. | `generation_failed`, `package_complete` |
| `generation_failed` | No complete final package was committed. | `accepted_plan` |
| `package_complete` | All five validated artifacts were committed together. | terminal |

Only `accepted_plan` may transition to `generating`.

## Workflow

### 1. Validate input

Receive `topic`, `time_budget`, `current_level`, `learning_goal`, optional
`preferred_language`, and optional `source_material`.

Validation:

- reports all detectable field errors without guessing replacements;
- normalizes time to positive integer minutes;
- defaults language to bilingual Chinese-English;
- validates optional inline text or a readable local source path;
- produces canonical input with no volatile data.

Invalid input returns to the user for correction. It never advances to
planning.

### 2. Generate deterministic draft plan

The planner applies versioned, explicit rules to canonical input. It assigns
stable unit and exercise IDs, fixed ordering, and a time allocation whose total
equals the budget. Optional source references use stable source locations.

The result is marked `draft`. No final learning artifacts are written at this
stage.

### 3. User review or revision

Present the complete draft plan and its normalized assumptions. The user may:

- accept it unchanged;
- revise supported fields such as unit order, time allocation, objectives, or
  exercises;
- reject it.

Revisions are validated against the same invariants. Invalid revisions remain
in `draft_plan` with actionable errors. A valid revision becomes the updated
plan and is accepted only through the user's review action. Rejection stops
generation.

### 4. Generate final learning package

The generators consume only the accepted plan. In stable order they build:

1. `learn.md`;
2. `practice.ipynb`;
3. `solution.ipynb`;
4. `mistakes.md`;
5. `summary.md`.

Generation first occurs in memory or a staging location. Validate filenames,
notebook structure, required sections, stable IDs, ordering, and cross-file
alignment. Commit the package only when all five artifacts pass validation.

## Deterministic rules

- Identical canonical input and versioned rules create an identical draft.
- Identical accepted plans and templates create byte-identical artifacts.
- Sorting and remainder allocation use documented stable order.
- Generators cannot make new planning decisions.
- Timestamps, randomness, execution counts, network state, and environment-
  dependent paths do not enter artifact content.
- The absence of source material never triggers retrieval or factual invention.

## Failure paths

| Failure | Required behavior |
| --- | --- |
| Missing or invalid field | Return field-specific errors; create no plan. |
| Missing, unreadable, or unsupported source file | Return a source error; do not ignore it. |
| Planner invariant failure | Return no draft; identify the violated invariant. |
| Invalid user revision | Keep the plan in review; generate no package. |
| Draft or rejected plan sent to generator | Refuse generation. |
| Artifact validation failure | Commit no final package. |
| Existing non-empty output destination | Refuse overwrite by default. |
| Filesystem commit failure | Report failure; do not claim package completion. |

## Review checkpoint

The specification milestone itself uses the same philosophy: these documents
must be reviewed before implementation begins. Review may accept the contracts
or request targeted revisions; it does not authorize unplanned future scope.

