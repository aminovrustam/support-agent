from __future__ import annotations

import logging
from typing import Any

from app.rag.vector_store import KnowledgeVectorStore

logger = logging.getLogger(__name__)


def search_knowledge_base(
    query: str,
    top_k: int = 4,
    vector_store: KnowledgeVectorStore | None = None,
) -> list[dict[str, Any]]:
    logger.info("Tool called: search_knowledge_base top_k=%s", top_k)
    if not query.strip():
        return []
    store = vector_store or KnowledgeVectorStore()
    return store.search(query=query, top_k=top_k)
