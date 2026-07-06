# AGENTS.md

## Project goal

Build `personal-learning-agent`: a modular Python system that turns a `topic`,
`time_budget`, `current_level`, and `learning_goal` into a deterministic
learning package. `source_material` is optional and is not required for the
first MVP.

The first MVP is a transparent, local workflow. Establish stable schemas,
planning rules, file contracts, and tests before introducing probabilistic or
agentic behavior.

## Current stage and source of truth

- The project is in specification and deterministic-workflow design.
- Define and review project specifications before writing core application
  code.
- Specifications must state the MVP boundary, inputs, output schemas, planner
  rules, file-generation contracts, failure behavior, and acceptance criteria.
- Do not describe planned behavior as implemented.
- Create only the files needed for the active milestone; do not scaffold the
  entire future architecture in advance.

## MVP input contract

- `topic`: required string;
- `time_budget`: required string or structured duration;
- `current_level`: required enum, such as `beginner`, `intermediate`, or
  `advanced`;
- `learning_goal`: required string;
- `preferred_language`: optional, default bilingual Chinese-English;
- `source_material`: optional text or file path.

Validate inputs before planning. Specifications must define normalization,
validation errors, and the canonical structured representation used by the
deterministic planner.

## Human review workflow

Follow this sequence:

1. validate user input;
2. generate a deterministic draft plan;
3. allow the user to review or revise the plan;
4. generate the final learning package only after the plan is accepted or
   updated.

Do not bypass the review step or generate final learning artifacts from an
unreviewed draft plan.

## MVP boundaries

Build the deterministic path first. Given the same normalized inputs and
configuration, the planner and generators must produce the same plan, file
set, ordering, and structured content.

Do **not** add in the first MVP:

- OpenAI API calls or any other hosted model calls;
- LangChain, LangGraph, autonomous agents, tool loops, or agent memory;
- embeddings, vector databases, or retrieval infrastructure unless a later
  reviewed specification explicitly requires them;
- hidden fallback behavior that makes tests or output nondeterministic.

Prefer plain Python, explicit rules, local fixtures, and dependency injection
at future integration boundaries.

## Required documentation

Create and maintain these files at the indicated paths when their content
becomes relevant:

- `README.md`: truthful project status, setup, supported workflows, commands,
  output layout, and current limitations;
- `DECISIONS.md`: dated architecture decisions with context, options, decision,
  reasoning, and consequences;
- `DEBUG_LOG.md`: reproducible failures, observed symptoms, root cause, fix,
  verification, and unresolved follow-ups;
- `docs/PROJECT_SPEC.md`: reviewed MVP requirements, input and output contracts,
  validation rules, acceptance criteria, and explicit non-goals;
- `docs/WORKFLOW.md`: the deterministic planning, human review, revision, and
  final generation workflow, including state transitions and failure paths;
- `SKILLS_REUSE_PLAN.md`: required before reusing any existing Codex skill;
  identify each candidate skill, the need it serves, what will be reused, what
  will remain project-specific, and how reuse will be verified.

Keep documentation aligned with actual behavior. Never invent commands,
features, test results, metrics, or generated examples.

## Skill reuse

- Do not reuse, copy, invoke, or adapt an existing skill until
  `SKILLS_REUSE_PLAN.md` has been written and reviewed for that reuse.
- Reuse only the smallest relevant part of a skill.
- Keep project contracts and domain logic in this repository rather than
  hiding them inside a reused skill.
- Record meaningful reuse tradeoffs in `DECISIONS.md`.

## Architecture and Python guidance

Keep the system modular and testable, with clear boundaries between:

1. schemas that validate inputs, plans, and generated artifacts;
2. a deterministic planner that converts validated inputs into an explicit
   learning plan;
3. generators that turn the plan into files without independently changing
   planning decisions;
4. filesystem orchestration that validates paths and writes the complete
   artifact set.

Use typed Python with small, explicit interfaces. Prefer validated schema
objects over loosely structured dictionaries. Keep pure planning and content
transformation separate from filesystem side effects. Pass clocks, IDs,
randomness, and external integrations through explicit interfaces if they are
ever introduced.

Generators must not silently omit required artifacts, overwrite unrelated
user files, or produce partially successful packages without a clear error.

## Learning output contract

Each completed learning package must contain:

- `learn.md`: structured teaching content and learning objectives;
- `practice.ipynb`: learner-facing exercises without exposed solutions;
- `solution.ipynb`: corresponding worked solutions and explanations;
- `mistakes.md`: common mistakes, diagnostics, and correction guidance;
- `summary.md`: concise review of the main concepts and next steps.

Specifications must define how these files correspond to the same plan,
including stable topic and exercise identifiers. Notebook generation must use
valid notebook schemas and deterministic cell ordering. Practice and solution
notebooks must stay aligned.

## Testing and debugging

- Write focused failing tests before implementing planner or generator
  behavior.
- Add tests for deterministic planner output, including stable ordering,
  validation failures, empty or invalid inputs, and repeat runs.
- Add tests for file generation, including the complete required file set,
  deterministic content, valid notebooks, practice/solution alignment, safe
  path handling, and defined overwrite behavior.
- Use temporary directories and synthetic fixtures. Tests must not call
  external services.
- For bugs, reproduce the issue with the smallest regression test, confirm the
  failure, make the smallest fix, and rerun relevant checks.
- Record nontrivial debugging findings in `DEBUG_LOG.md`. If a check cannot
  run, report the exact blocker rather than claiming success.

## Definition of done for the first MVP

The first MVP is complete only when:

- reviewed specifications define the deterministic workflow and contracts;
- schemas, planner, generators, and filesystem orchestration remain separate;
- identical inputs produce identical plans and learning artifacts;
- all five required learning outputs are generated and mutually consistent;
- deterministic planner and file-generation tests pass;
- no OpenAI API, LangChain, or other probabilistic runtime dependency has been
  introduced;
- `README.md`, `DECISIONS.md`, and `DEBUG_LOG.md` accurately reflect the
  implemented state;
- any reused skill is covered by `SKILLS_REUSE_PLAN.md`.
