import inspect

import learning_agent.content_templates as content_templates
from learning_agent.content_templates import (
    RAG_TEMPLATE,
    resolve_content_template,
)


def test_rag_topic_resolves_to_rag_template() -> None:
    assert resolve_content_template("RAG") == RAG_TEMPLATE


def test_rag_aliases_resolve_to_same_template() -> None:
    aliases = (
        "Retrieval-Augmented Generation",
        "retrieval augmented generation",
        "rag basics",
    )

    assert tuple(resolve_content_template(alias) for alias in aliases) == (
        RAG_TEMPLATE,
        RAG_TEMPLATE,
        RAG_TEMPLATE,
    )


def test_unsupported_topic_uses_generic_fallback() -> None:
    assert resolve_content_template("Graph theory") is None


def test_template_layer_introduces_no_external_service_imports() -> None:
    source = inspect.getsource(content_templates).lower()

    for forbidden in ("openai", "deepseek", "langchain", "langgraph", "chromadb", "faiss"):
        assert forbidden not in source
