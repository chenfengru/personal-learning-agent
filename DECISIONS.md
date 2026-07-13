# Architecture Decisions

This log records accepted project decisions. Future changes should append a new
entry or explicitly supersede an earlier decision rather than silently editing
history.

## 2026-07-07 — Specification before core code

### Context

The project is new, and its contracts need to be stable before implementation.

### Options considered

- begin with an application scaffold and refine contracts during coding;
- define the MVP inputs, workflow, outputs, and acceptance criteria first.

### Decision

Complete and review the specification milestone before writing core Python
application code or scaffolding the future architecture.

### Reasoning

Contract-first work makes the deterministic behavior testable and limits scope
drift.

### Consequences

The repository currently contains documentation only. Implementation begins
only after the specification is accepted.

## 2026-07-07 — Deterministic, local first MVP

### Context

The project needs a reproducible foundation before probabilistic integrations
are considered.

### Options considered

- use hosted language models or agent frameworks in the initial workflow;
- use explicit validation, planning rules, templates, and local file output.

### Decision

The first MVP will be local and deterministic. It will not use OpenAI API,
DeepSeek API, LangChain, LangGraph, vector databases, retrieval, autonomous
agents, or agent memory.

### Reasoning

Rule-driven behavior can be understood, tested, and repeated without external
state, network availability, or model variation.

### Consequences

The first MVP has intentionally limited topic-content synthesis. Optional
source material may ground content, but missing facts must not be invented.

## 2026-07-07 — Human approval gates final generation

### Context

A deterministic plan can still misunderstand the learner's intent or allocate
time poorly.

### Options considered

- generate artifacts immediately after validation;
- expose a draft plan and require acceptance or revision before generation.

### Decision

Final package generation is allowed only after the user has accepted the draft
plan or submitted revisions that produce the updated plan used for generation.

### Reasoning

The review gate keeps the learner in control without adding agentic behavior.

### Consequences

The workflow requires explicit draft and accepted-plan states. Generators must
reject unreviewed plans.

## 2026-07-07 — Stable plan identifiers connect all artifacts

### Context

Five generated files must describe the same topics and exercises.

### Options considered

- let each generator independently organize content;
- generate all files from one accepted plan with stable identifiers.

### Decision

All generators will consume the same accepted plan. Topic IDs and exercise IDs
will be assigned deterministically and reused across artifacts.

### Reasoning

Shared identifiers make alignment and completeness mechanically testable.

### Consequences

Generators may format content but may not independently add, remove, or reorder
planned topics and exercises.

## 2026-07-07 — Accept skill reuse boundaries for deterministic MVP

### Context

Five reusable skills were inspected and classified in
`SKILLS_REUSE_PLAN.md`. The project needs to benefit from established workflows
without importing generic assumptions that weaken its deterministic contracts
or expand the MVP.

### Options considered

- copy or adapt skill code and templates into the project;
- delegate project contracts to reusable skills;
- reuse approved workflow guidance while retaining project-owned contracts.

### Decision

Accept the classifications and boundaries in `SKILLS_REUSE_PLAN.md`. Reusable
skills provide workflow guidance only. Project-specific schemas, planner rules,
output contracts, human review gates, and deterministic behavior remain owned
and defined by this repository.

### Reasoning

This boundary preserves useful planning, documentation, and test-first habits
without allowing external skill conventions to replace the accepted project
specification or create hidden runtime behavior.

### Consequences

No skill code or templates are copied by this decision. Any later adaptation
must stay within the accepted classification, use the smallest relevant
guidance, and be verified against `AGENTS.md`, `docs/PROJECT_SPEC.md`, and
`docs/WORKFLOW.md`. Broader reuse requires a new reviewed decision.

## 2026-07-12 — Adopt frontend-first local MVP instead of CLI-first workflow

### Context

The deterministic backend now validates learner input, creates and reviews
plans, generates required artifacts, and writes complete packages. The next
user-facing milestone had considered a minimal CLI, but plan review and
revision benefit from displaying ordered units, allocations, objectives,
completion checks, and exercises together.

### Options considered

- add a minimal CLI as the primary local interface;
- build a small local Streamlit frontend that calls Python modules directly;
- introduce a separate API server and JavaScript frontend.

### Decision

Adopt a frontend-first local MVP using Streamlit. The planned frontend will
call the existing schema, planner, review, artifact, generator, and package
modules directly in one local Python process. A CLI is not part of this
frontend milestone, and no frontend code is authorized by this decision.

### Reasoning

A visual review flow makes the human approval gate and supported revisions
clearer while keeping the implementation small. Direct module calls preserve
existing deterministic boundaries without adding an HTTP contract, service
process, or duplicated domain logic.

### Consequences

The next implementation specification targets a local Streamlit UI with input,
draft review, revision and acceptance, package generation, and output preview
states. Draft or rejected plans remain ineligible for generation. FastAPI,
React, Next.js, authentication, databases, deployment, external model APIs,
retrieval, and agent behavior remain out of scope.

## 2026-07-13 — Use curated deterministic content templates before LLM integration

### Context

The deterministic backend can already generate the required five-file package,
but generic plan-derived content is often too broad for supported learning
topics. The project needs richer educational output while preserving the local
MVP boundary.

### Options considered

- keep all generated content generic until model integration;
- add hosted model calls to synthesize lesson content;
- add reviewed local templates for explicitly supported topics.

### Decision

Use curated deterministic content templates for supported topics before any
LLM integration. The first supported template is RAG. Templates enrich
Markdown and notebook generators from local structured data only.

### Reasoning

Curated templates improve learner usefulness while keeping output repeatable,
reviewable, testable, and free of external runtime dependencies. They also
make the future boundary clearer: model integration can be considered later
without weakening the deterministic baseline.

### Consequences

Unsupported topics continue using the generic fallback and must not invent
topic-specific facts. New templates require explicit tests for alias
resolution, fallback behavior, generated content, deterministic repeated
generation, and absence of forbidden service dependencies. OpenAI API,
DeepSeek API, LangChain, LangGraph, vector databases, retrieval runtime,
autonomous agents, and memory remain out of scope for this milestone.
