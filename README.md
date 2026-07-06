# personal-learning-agent

`personal-learning-agent` is a planned local Python project for producing a
reviewed learning package from a small, explicit input contract.

## Project status

**Specification milestone only.** The MVP contracts and workflow are being
defined. No core Python application, CLI, planner, generator, or automated test
suite has been implemented yet.

The current sources of truth are:

- [`AGENTS.md`](AGENTS.md) for project working rules;
- [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) for the MVP contract;
- [`docs/WORKFLOW.md`](docs/WORKFLOW.md) for workflow states and transitions;
- [`DECISIONS.md`](DECISIONS.md) for accepted architecture decisions;
- [`SKILLS_REUSE_PLAN.md`](SKILLS_REUSE_PLAN.md) for proposed skill reuse.

## Planned MVP

The MVP will accept:

- `topic` (required);
- `time_budget` (required);
- `current_level` (required: beginner, intermediate, or advanced);
- `learning_goal` (required);
- `preferred_language` (optional; defaults to bilingual Chinese-English);
- `source_material` (optional text or local file path).

It will follow a human-reviewed workflow:

1. validate and normalize input;
2. create a deterministic draft plan;
3. let the user accept or revise that plan;
4. generate a final package only from the accepted or updated plan.

The planned package contains exactly these required artifacts:

- `learn.md`;
- `practice.ipynb`;
- `solution.ipynb`;
- `mistakes.md`;
- `summary.md`.

## Deterministic boundary

For the same canonical input, accepted plan, templates, and generator version,
the planned MVP must produce the same ordered plan and artifact contents. It
will use explicit rules and local templates, not model inference.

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

## Setup and usage

There are no installation or run commands yet because application code has not
been created. Commands will be documented only after they exist and have been
verified.

