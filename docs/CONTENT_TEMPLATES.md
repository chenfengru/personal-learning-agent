# Content Templates

## Purpose

Curated content templates are local, deterministic teaching packs for topics
the project explicitly supports. They make generated lessons more useful
without adding hosted model calls, retrieval infrastructure, or hidden
probabilistic behavior.

Templates enrich the existing accepted-plan workflow. They do not replace the
planner, change unit IDs, change exercise IDs, or bypass human review.

## Deterministic behavior

Templates are plain Python data structures stored in this repository. The
resolver maps normalized topic aliases to a fixed template. Given the same
accepted plan and template version, Markdown and notebook generators produce
the same content.

The template layer does not use:

- OpenAI API;
- DeepSeek API;
- LangChain or LangGraph;
- vector databases or retrieval runtime;
- network calls;
- timestamps;
- random IDs;
- autonomous agents or memory.

## Supported topics

### RAG

The first supported curated topic is Retrieval-Augmented Generation (RAG).

Supported aliases include:

- `RAG`;
- `Retrieval-Augmented Generation`;
- `retrieval augmented generation`;
- `rag basics`.

The RAG template includes:

- core concepts such as query, chunking, embeddings, vector database,
  retriever, reranking, context construction, generator / LLM, evaluation, and
  hallucination risk;
- deterministic pipeline steps;
- a simple architecture explanation;
- practical mini tasks;
- topic-specific common mistakes;
- a review checklist;
- suggested next steps.

## Fallback behavior

Unsupported topics use the existing generic deterministic output. The generic
path remains plan-derived and avoids unsupported topic-specific factual claims.

This means a topic such as `Graph theory` still produces the five required
files, but without curated RAG-specific sections.

## Adding a new template safely

To add another topic:

1. Add a structured `ContentTemplate` in
   `src/learning_agent/content_templates.py`.
2. Add only concise, reviewed, deterministic educational content.
3. Add aliases through the resolver; keep alias matching explicit.
4. Add tests for alias resolution, fallback preservation, Markdown enrichment,
   notebook enrichment, deterministic repeated generation, and absence of
   forbidden service dependencies.
5. Do not add model calls, network calls, retrieval infrastructure, vector
   databases, agent memory, or nondeterministic behavior.
6. Verify that unsupported topics still use the generic fallback.
