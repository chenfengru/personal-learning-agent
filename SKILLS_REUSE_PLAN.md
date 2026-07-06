# Skills Reuse Plan

## Project Goal

Build `personal-learning-agent`, a local, deterministic workflow that validates
learner input, creates a draft plan, pauses for human review or revision, and
generates the final five-file learning package only from an accepted plan.

The intended user is a learner who supplies:

- `topic`;
- `time_budget`;
- `current_level`;
- `learning_goal`;
- optional `preferred_language`, defaulting to bilingual Chinese-English;
- optional inline or local-file `source_material`.

The required final artifacts are `learn.md`, `practice.ipynb`,
`solution.ipynb`, `mistakes.md`, and `summary.md`.

## Current Milestone

The project is in specification and deterministic-workflow design. No core
Python application, schemas, planner, generators, source tree, or test suite
exists yet. The current deliverable is this evidence-based reuse plan; no skill
code, prompts, templates, scripts, assets, or configuration will be copied or
adapted during this milestone.

The project contracts are defined by:

- `AGENTS.md`;
- `docs/PROJECT_SPEC.md`;
- `docs/WORKFLOW.md`.

## Assumptions and Constraints

- The inspected Markdown files are reusable workflow instructions, not
  project dependencies.
- Classifications describe proposed project use. Except for
  `skill_reuse_planner.md`, which the user explicitly requested for this
  planning task, `Reuse now` still requires acceptance of this plan before use.
- Project-owned input schemas, plan states, deterministic rules, output
  contracts, stable IDs, review gates, and verification criteria must not be
  delegated to a generic skill.
- The first MVP excludes OpenAI API, DeepSeek API, other hosted models,
  LangChain, LangGraph, vector databases, retrieval, agents, and agent memory.
- Final generation must remain gated by user acceptance or valid revision of
  the draft plan.
- Existing project paths take precedence over skill defaults. In particular,
  this project uses `docs/PROJECT_SPEC.md`, `docs/WORKFLOW.md`, and root
  `DEBUG_LOG.md`; it does not currently use `docs/PLAN.md` or
  `docs/DEBUG_LOG.md`.
- No `src/`, `tests/`, `schema.py`, `planner.py`, generator file, or future
  architecture scaffold may be created as part of skill reuse planning.

## Inspected Skill Inventory

All five requested files were accessible and read in full.

| Skill | Location | Purpose | Compatibility summary |
| --- | --- | --- | --- |
| Skill Reuse Planner | `../codex-skills/skills/skill_reuse_planner.md` | Inspect candidates, classify reuse, define boundaries, and obtain acceptance before copying or adapting resources. | Directly compatible with the current task and project reuse policy. |
| Project Planner | `../codex-skills/skills/project_planner.md` | Produce an implementation-ready AI/data project plan in `docs/PLAN.md` before code. | Its generic scoping and milestone checks help, but its required file, internship framing, and AI-design sections do not match the current contracts without adaptation. |
| README Builder | `../codex-skills/skills/readme_builder.md` | Maintain a truthful, stage-aware README without invented features, commands, or results. | Strong match for the current planning README when constrained by repository evidence. |
| Test-first Debugger | `../codex-skills/skills/test_first_debugger.md` | Reproduce bugs or risky behavior with a failing test, apply the smallest fix, verify, and log it. | Strong future implementation discipline, but its debug-log path and AI/RAG examples require project-specific adaptation. |
| AGENTS Updater | `../codex-skills/skills/agents_updater.md` | Keep `AGENTS.md` aligned with the current plan without implementing code. | The narrow-update principle fits, but the skill assumes `docs/PLAN.md` and omits this project's split specification/workflow sources. |

## Skill Decisions

| Skill | Classification | Reusable parts | Project-specific parts | Rationale |
| --- | --- | --- | --- | --- |
| Skill Reuse Planner | Reuse now | Discovery workflow; evidence-based inventory; exact three-way classification; reuse-boundary checklist; acceptance gate; durable-decision test. | Candidate set; deterministic learning contracts; repository paths; prohibited technologies; acceptance record for this project. | It directly governs the requested task and matches `AGENTS.md`. The user explicitly authorized its use for this planning pass. |
| Project Planner | Adapt later | Problem/MVP questions; must-have versus out-of-scope separation; small milestones; implementation order; testing, risk, and acceptance checklists. | `docs/PROJECT_SPEC.md` and `docs/WORKFLOW.md`; learner input and output contracts; human review state machine; deterministic rules; project milestones. | Useful planning guidance exists, but direct use would create `docs/PLAN.md`, add irrelevant AI/internship sections, and risk scaffolding a larger architecture. |
| README Builder | Reuse now | Repository inspection first; planning/working/portfolio stage detection; truthful status; no invented commands, metrics, outputs, or features; limitations check. | Project wording; actual paths; deterministic workflow; five output artifacts; human review gate; technology exclusions; commands only after implementation. | It can maintain the existing planning README with little process change and reinforces the repository's truthfulness rules. It is not being invoked to edit README in this task. |
| Test-first Debugger | Adapt later | Red-green-minimal-fix sequence; focused deterministic regression tests; smallest relevant test first; verification ladder; no invented passes; narrow changes. | Root `DEBUG_LOG.md` format; planner determinism; input normalization; review-state transitions; five-file atomic generation; notebook alignment and safe paths. | It becomes valuable when implementation starts, but there is currently no code or test suite to debug, and its default `docs/DEBUG_LOG.md` path conflicts with this project. |
| AGENTS Updater | Adapt later | Narrow policy extraction; milestone alignment; removal of stale commands; explicit no-go items; no source-code creation. | Read `docs/PROJECT_SPEC.md` and `docs/WORKFLOW.md` instead of `docs/PLAN.md`; preserve this project's input/output contracts, review gate, deterministic rules, and root documentation paths. | The update discipline fits after a significant accepted specification or milestone change, but direct use currently reads the wrong source-of-truth path. |

## Detailed Reuse Boundaries

### Skill Reuse Planner — Reuse now

**Reusable parts**

- Inspect actual skill contents rather than classifying by filename.
- Use one classification per candidate: `Reuse now`, `Adapt later`, or
  `Do not use`.
- Separate generic workflow guidance from local product contracts.
- Stop before copying or adapting resources until the reuse plan is accepted.
- Add only consequential accepted reuse decisions to `DECISIONS.md`.

**Project-specific parts**

- This repository's deterministic input, draft-plan, review, and artifact
  contracts.
- The exact allowed files and current specification-only milestone.
- The fact that skill resources live outside the project repository.

**Rationale**

The skill is purpose-built for the present task and does not require code or
architecture changes.

**Risks**

- Treating inspection as approval to copy resources.
- Treating a classification as permission for broader future use.
- Recording routine inventory noise as architecture decisions.

**Verification method**

- Confirm every requested skill was read in full and classified exactly once.
- Confirm reusable and local elements are separated.
- Confirm only `SKILLS_REUSE_PLAN.md` changed unless an accepted durable
  decision justified a `DECISIONS.md` entry.
- Confirm no skill code or resources were copied.

### Project Planner — Adapt later

**Reusable parts**

- Questions about user, problem, smallest useful version, inputs, outputs, and
  testability.
- Must-have, later, and explicitly excluded scope categories.
- Small milestone and risk checklists.

**Project-specific parts**

- `docs/PROJECT_SPEC.md` remains the contract; `docs/WORKFLOW.md` remains the
  state-transition source.
- The project is a deterministic learning-workflow product, not inherently a
  RAG, agent, ML experiment, or internship portfolio project.
- Input normalization, accepted-plan state, stable IDs, byte determinism, and
  package atomicity remain locally defined.

**Rationale**

The planner's generic questions are useful for later milestone refinement, but
its mandatory `docs/PLAN.md`, large template, AI/ML framing, and suggested
future architecture conflict with the current small contract-first structure.

**Risks**

- Creating a duplicate planning source of truth.
- Adding irrelevant model, retrieval, agent, evaluation, portfolio, or folder
  sections.
- Scaffolding a full future tree before the active milestone needs it.

**Verification method**

- Use only an explicitly selected checklist subset after plan acceptance.
- Diff project documentation to ensure no `docs/PLAN.md` or speculative tree
  appears.
- Check every retained planning item against `AGENTS.md`,
  `docs/PROJECT_SPEC.md`, and `docs/WORKFLOW.md`.

### README Builder — Reuse now

**Reusable parts**

- Inspect repository evidence before writing.
- Select the truthful README stage.
- Clearly distinguish planned, implemented, and excluded behavior.
- Never invent commands, dependencies, outputs, metrics, screenshots, or test
  results.
- Keep limitations visible.

**Project-specific parts**

- The planning-only status and real documentation links.
- Exact input and five-artifact output contracts.
- Human review before final generation.
- Deterministic local templates and the limitation on unsourced factual
  content.
- Actual commands and dependencies, once implemented and verified.

**Rationale**

The skill's core truthfulness and stage-awareness rules already fit the current
README policy. Its larger portfolio-oriented outline should remain optional,
not mandatory.

**Risks**

- Expanding the README into interview marketing before a working MVP exists.
- Adding installation, run, test, architecture, or evaluation claims too early.
- Importing AI/RAG-specific sections that are explicitly out of scope.

**Verification method**

- Compare every README claim with files and verified behavior in the current
  repository.
- Confirm the README still says no core implementation exists until that
  changes.
- Confirm commands appear only after they run successfully.
- Confirm planned behavior is labeled and prohibited technologies remain
  excluded.

### Test-first Debugger — Adapt later

**Reusable parts**

- Define expected versus actual behavior.
- Add the smallest deterministic failing test first.
- Confirm the failure reason, make the smallest implementation fix, and rerun
  narrow then broader checks.
- Never weaken tests, hide errors, call live models, or invent successful runs.

**Project-specific parts**

- Use root `DEBUG_LOG.md`, not `docs/DEBUG_LOG.md`.
- Use synthetic learner inputs and temporary directories.
- Cover canonical duration, stable IDs/order, review gating, artifact
  completeness, notebook validity/alignment, safe paths, and atomic writes.
- Exclude AI response, retrieval, evidence, resume, API, and CLI assumptions
  unless a later accepted milestone actually adds such an interface.

**Rationale**

The method aligns with `AGENTS.md`, but meaningful use starts only when tests
and implementation are authorized. The logging convention must be adapted.

**Risks**

- Creating tests or source files during the current documentation milestone.
- Logging to a duplicate location.
- Copying irrelevant AI/RAG fixtures and assertions.
- Treating a test collection failure as a product regression without checking
  whether the implementation milestone has begun.

**Verification method**

- Before use, confirm implementation has been explicitly authorized.
- Confirm the first change is a focused failing test for an accepted contract.
- Confirm debug records use root `DEBUG_LOG.md` and list real commands/results.
- Confirm no external service is called by normal tests.

### AGENTS Updater — Adapt later

**Reusable parts**

- Keep `AGENTS.md` concise, strict, milestone-specific, and policy-like.
- Read project evidence first.
- Remove stale commands and avoid copying an entire plan.
- Update only `AGENTS.md` during a dedicated updater task.

**Project-specific parts**

- Read `docs/PROJECT_SPEC.md` and `docs/WORKFLOW.md` as the planning sources,
  plus `README.md` and current `AGENTS.md`.
- Preserve the current input contract, output contract, review gate, local
  deterministic boundary, documentation paths, and skill acceptance policy.
- Add privacy or grounding rules only when supported by accepted project scope.

**Rationale**

The updater's narrow-edit behavior is useful after an accepted milestone
change. It cannot be reused directly because it requires a nonexistent
`docs/PLAN.md` and assumes a somewhat different project document structure.

**Risks**

- Replacing project-specific rules with generic AI-project guidance.
- Inventing environment assumptions or commands.
- Updating `AGENTS.md` before the underlying specification change is accepted.
- Creating `docs/PLAN.md` solely to satisfy the skill.

**Verification method**

- Adapt the read set before invoking the workflow.
- Diff only `AGENTS.md` in a dedicated updater task.
- Cross-check every changed rule against the accepted specification and
  workflow.
- Confirm no source files or unverified commands were added.

## Proposed Reuse Sequence

1. Use `skill_reuse_planner.md` for this inventory and acceptance gate; this
   step was explicitly requested and is complete.
2. Record the user's acceptance of these classifications and boundaries. Do
   not copy or adapt resources merely because the plan is accepted.
3. After acceptance, use `readme_builder.md` only when README maintenance is
   requested, with repository truth as the authority.
4. When implementation is explicitly authorized, adapt the test-first workflow
   to root `DEBUG_LOG.md` and project-specific deterministic contracts.
5. Adapt selected project-planner checklists only for a later milestone that
   needs additional planning; do not create a parallel `docs/PLAN.md` by
   default.
6. Adapt the AGENTS updater only after an accepted specification or milestone
   change, using this project's actual sources of truth.

## Acceptance Status

**Accepted.**

On 2026-07-07, the user accepted the classifications and reuse boundaries in
this plan. `skill_reuse_planner.md` and `readme_builder.md` are classified
`Reuse now`; `project_planner.md`, `test_first_debugger.md`, and
`agents_updater.md` are classified `Adapt later`.

No skill code, prompt, template, script, asset, or configuration has been
copied or modified. Acceptance authorizes only the workflow-guidance boundaries
described here. The durable boundary decision is recorded in `DECISIONS.md`.
