# Local Frontend UI Workflow

## Status

This is a UX workflow specification for a planned Streamlit frontend. No
frontend code is implemented in this milestone.

## Workflow overview

```text
Input
  -> validate
  -> Draft plan review
  -> revise and revalidate, or explicitly accept
  -> Package generation
  -> Output preview
```

Only an accepted backend plan may enter package generation.

## UI state model

| UI state | Backend value | Available actions | Forbidden action |
| --- | --- | --- | --- |
| `input` | Raw fields only | Validate and create draft | Generate package |
| `input_error` | No canonical input or plan | Correct fields and retry | Create or accept plan |
| `draft_review` | `DraftLearningPlan` with `draft` status | Inspect, revise, accept, start over | Generate package |
| `revision_error` | Unchanged valid draft plus errors | Correct revision, cancel, retry | Accept invalid revision or generate |
| `accepted` | Plan with `accepted` status | Choose safe output and generate | Edit without returning to draft review |
| `generation_error` | Accepted plan plus error | Correct output settings or retry | Show successful output |
| `package_complete` | Accepted plan and committed package path | Preview files or start over | Mutate package through preview |

## Step 1: Input

The learner enters topic, time budget, current level, learning goal, optional
preferred language, and optional explicitly typed source material.

When **Generate draft plan** is selected, the frontend calls
`CanonicalLearningInput.from_raw()` from `learning_agent.schema`.

- Validation failure keeps the learner on the input screen.
- Validation success passes the canonical object to
  `learning_agent.planner.create_draft_plan()`.
- The result must have `review_status = draft`.
- No generator or package writer is called in this step.

## Step 2: Draft plan review

The frontend renders the normalized request and complete plan in stable order.
Unit and exercise IDs are always visible. The allocated-minute total is shown
next to the canonical budget.

The learner chooses one of three paths:

1. **Accept plan** calls `learning_agent.review.accept_plan()` and moves to
   package generation.
2. **Revise plan** opens revision controls without changing status.
3. **Start over** discards the current in-memory plan and returns to input.

There is no package-generation button on this screen.

## Step 3: Revision and acceptance

Revision controls map directly to `UnitRevision`, `ExerciseRevision`, and
`PlanRevision` from `learning_agent.review`. IDs are labels, not editable
fields.

When **Apply revisions** is selected:

1. construct the revision object in stable plan order;
2. call `revise_plan()` with the current draft;
3. display the returned validated draft;
4. show errors without changing or accepting the plan when validation fails.

Applying a revision is not acceptance. The learner must inspect the updated
draft and select **Accept current plan**, which calls `accept_plan()`.

If a later product version permits returning from an accepted plan to editing,
it must construct a new draft review cycle. It must not silently mutate an
accepted plan while retaining accepted status.

## Step 4: Package generation

Before displaying the generation action, the frontend checks the plan through
`learning_agent.review.is_plan_accepted()` or `require_accepted_plan()`. The
package writer performs the same guard again.

The learner supplies an output root and package name. On **Generate learning
package**, the frontend calls
`learning_agent.package.write_learning_package()` exactly once for the user
action. That function remains responsible for:

- accepted-plan enforcement;
- building all five artifacts in memory;
- manifest and reference validation;
- safe package-name and path handling;
- no-overwrite behavior;
- staging and complete commit.

The UI reports success only from the returned committed package path. A failure
keeps the accepted plan available for a deliberate retry.

## Step 5: Output preview

After successful generation, show:

1. the package path;
2. the five filenames in contract order;
3. read-only content previews.

Markdown files may be rendered and optionally shown as source text. Notebook
previews show static cells or a summary without executing code. Preview logic
must validate that a requested file belongs to the returned package directory
and is one of the five required artifact names.

## Backend calls by screen

| Screen | Direct backend calls |
| --- | --- |
| Input | `CanonicalLearningInput.from_raw()`, `create_draft_plan()` |
| Draft review | No transformation call until the learner chooses revise or accept |
| Revision/acceptance | `revise_plan()`, `accept_plan()`, optionally `reject_plan()` if rejection is exposed |
| Package generation | `require_accepted_plan()`, `write_learning_package()` |
| Output preview | Read only committed files; use `required_artifact_names()` for the allowed set |

The frontend does not call generators directly during normal package creation.
The package assembler owns generator orchestration and complete-manifest
validation.

## Rerun and state rules

Streamlit reruns the script when widget state changes. The future implementation
must therefore follow these rules:

- creating a draft, applying revisions, accepting, and generating are explicit
  button-triggered transitions;
- a rerun alone never advances workflow state;
- input changes after draft creation either leave the reviewed snapshot intact
  or explicitly invalidate it and return to input;
- the accepted plan object, not a separate UI flag, controls generation;
- generation success is stored only after the package writer returns;
- stale errors are cleared only by a relevant new action or correction.

## Recovery paths

- Input error -> correct input -> validate again.
- Revision error -> correct revision -> apply again.
- Rejected or discarded draft -> return to input or intentionally create a new
  draft.
- Generation path error -> correct the output root or package name -> retry
  with the same accepted plan.
- Existing non-empty destination -> choose another package name or manage the
  existing directory outside the app; no overwrite toggle is in this MVP.
- Write or manifest failure -> show the backend error and no completed-package
  preview.

## UX acceptance checks

A later frontend implementation must demonstrate:

- clear progress through input, review, acceptance, generation, and preview;
- field errors adjacent to or clearly associated with their inputs;
- stable IDs and minute totals visible during review;
- an explicit difference between **Apply revisions** and **Accept plan**;
- no enabled path from draft review directly to generation;
- clear output location and five-file confirmation after success;
- no network, authentication, database, deployment, or model requirement.

