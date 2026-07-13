"""Curated deterministic educational content templates."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MistakeTemplate:
    """One deterministic topic-specific mistake entry."""

    title: str
    symptom: str
    correction: str
    reflection_prompt: str


@dataclass(frozen=True, slots=True)
class ContentTemplate:
    """Curated local content used to enrich generated artifacts."""

    template_id: str
    display_name: str
    aliases: tuple[str, ...]
    overview: str
    core_concepts: tuple[str, ...]
    pipeline_steps: tuple[str, ...]
    key_terms: tuple[str, ...]
    architecture_explanation: str
    mini_tasks: tuple[str, ...]
    mistakes: tuple[MistakeTemplate, ...]
    review_checklist: tuple[str, ...]
    next_steps: tuple[str, ...]


RAG_TEMPLATE = ContentTemplate(
    template_id="rag",
    display_name="Retrieval-Augmented Generation (RAG)",
    aliases=(
        "rag",
        "retrieval-augmented generation",
        "retrieval augmented generation",
        "rag basics",
    ),
    overview=(
        "RAG connects a user query with external knowledge before asking a "
        "generator or LLM to answer. The goal is to make answers more grounded "
        "while keeping the retrieval and generation steps inspectable."
    ),
    core_concepts=(
        "Query: the user's request that starts the pipeline.",
        "Chunking: splitting source documents into small passages that can be searched.",
        "Embeddings: numeric representations used to compare semantic similarity.",
        "Vector database: storage that supports similarity search over embeddings.",
        "Retriever: the component that selects likely relevant chunks for a query.",
        "Reranking: a second pass that reorders retrieved chunks by usefulness.",
        "Context construction: assembling selected chunks into a prompt-ready context.",
        "Generator / LLM: the model that writes the final answer from the query and context.",
        "Evaluation: checking retrieval quality and answer quality separately.",
        "Hallucination risk: the chance that an answer states unsupported information.",
    ),
    pipeline_steps=(
        "Receive and normalize the query.",
        "Split documents into chunks with stable metadata.",
        "Create embeddings for chunks and store them in a vector database.",
        "Use a retriever to find candidate chunks for the query.",
        "Optionally rerank candidates and keep the most useful evidence.",
        "Build context from selected chunks with source boundaries intact.",
        "Ask the generator or LLM to answer using the provided context.",
        "Evaluate retrieval, grounding, answer quality, and hallucination risk.",
    ),
    key_terms=(
        "query",
        "chunking",
        "embeddings",
        "vector database",
        "retriever",
        "reranking",
        "context construction",
        "generator / LLM",
        "evaluation",
        "hallucination risk",
    ),
    architecture_explanation=(
        "A simple RAG architecture has two paths: an indexing path that chunks "
        "documents and stores embeddings, and a question-answering path that "
        "retrieves chunks for a query, builds context, and sends that context "
        "to a generator or LLM."
    ),
    mini_tasks=(
        "Sketch a RAG pipeline from query to final answer and label each component.",
        "Given three short paragraphs, choose chunk boundaries and explain the tradeoff.",
        "Write two retrieval evaluation questions: one for recall and one for grounding.",
    ),
    mistakes=(
        MistakeTemplate(
            title="Chunks are too large or too small",
            symptom="Retrieved context is either noisy or missing the detail needed for the answer.",
            correction="Adjust chunking so each chunk keeps one coherent idea plus useful metadata.",
            reflection_prompt="Which chunk boundary would make this evidence easier to retrieve?",
        ),
        MistakeTemplate(
            title="Retriever output is trusted without checking",
            symptom="The generator answers confidently even when the retrieved chunks are weak.",
            correction="Inspect retrieved chunks, add reranking when needed, and evaluate recall separately.",
            reflection_prompt="What evidence shows that the retriever found the right source?",
        ),
        MistakeTemplate(
            title="Context construction hides source boundaries",
            symptom="It becomes hard to tell which document supports each part of the answer.",
            correction="Keep source labels and chunk boundaries visible in the constructed context.",
            reflection_prompt="How would you trace each answer claim back to a chunk?",
        ),
        MistakeTemplate(
            title="Hallucination risk is not evaluated",
            symptom="Answers sound fluent but include claims not supported by retrieved context.",
            correction="Evaluate grounding and unsupported claims, not only answer style.",
            reflection_prompt="Which sentence in the answer needs a source check?",
        ),
    ),
    review_checklist=(
        "Can you explain query, chunking, embeddings, vector database, retriever, reranking, context construction, generator / LLM, evaluation, and hallucination risk?",
        "Can you separate retrieval quality from generation quality?",
        "Can you describe where hallucination risk enters the pipeline?",
        "Can you propose one practical improvement for poor retrieved context?",
    ),
    next_steps=(
        "Build a toy RAG diagram using three documents and one query.",
        "Practice evaluating retrieved chunks before judging the final answer.",
        "Compare a weak context construction with a stronger source-labeled context.",
    ),
)

_TEMPLATES = (RAG_TEMPLATE,)


def resolve_content_template(topic: str) -> ContentTemplate | None:
    """Return a curated template for a supported topic alias, if available."""

    normalized = _normalize_topic(topic)
    for template in _TEMPLATES:
        if normalized in {_normalize_topic(alias) for alias in template.aliases}:
            return template
    return None


def _normalize_topic(topic: str) -> str:
    normalized = topic.strip().lower()
    normalized = normalized.replace("&", " and ")
    normalized = re.sub(r"[^a-z0-9]+", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()
