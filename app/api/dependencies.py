from __future__ import annotations

from app.llm.provider import LLMProvider, get_llm_provider


def get_llm_provider_dependency() -> LLMProvider:
    return get_llm_provider()
