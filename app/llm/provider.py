from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from typing import Any, Protocol

import httpx
from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMProvider(Protocol):
    def complete_json(
        self,
        messages: list[dict[str, str]],
        response_schema: type[BaseModel] | None = None,
    ) -> dict[str, Any]:
        ...


def _strip_json_fence(content: str) -> str:
    cleaned = content.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL)
    if match:
        return match.group(1).strip()
    return cleaned


def _chat_completions_url(base_url: str) -> str:
    normalized = base_url.rstrip("/")
    if normalized.endswith("/chat/completions"):
        return normalized
    return f"{normalized}/chat/completions"


class OpenAICompatibleLLMProvider:
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.chat_completions_url = _chat_completions_url(base_url)
        self.model = model
        self.timeout_seconds = timeout_seconds

    def complete_json(
        self,
        messages: list[dict[str, str]],
        response_schema: type[BaseModel] | None = None,
    ) -> dict[str, Any]:
        schema_messages = list(messages)
        if response_schema is not None:
            schema_messages.append(
                {
                    "role": "system",
                    "content": (
                        "Return only valid JSON matching this schema: "
                        f"{json.dumps(response_schema.model_json_schema(), ensure_ascii=False)}"
                    ),
                }
            )

        try:
            response = httpx.post(
                self.chat_completions_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": schema_messages,
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "LLM HTTP error status=%s url=%s body=%s",
                exc.response.status_code,
                exc.request.url,
                exc.response.text[:500],
            )
            raise RuntimeError(
                f"LLM request failed with HTTP {exc.response.status_code}"
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("LLM HTTP request failed: %s", exc)
            raise RuntimeError("LLM request failed") from exc

        content = payload["choices"][0]["message"]["content"]
        return json.loads(_strip_json_fence(content))


class RuleBasedLLMProvider:
    """Small local fallback that keeps the MVP usable without external LLM credentials."""

    def complete_json(
        self,
        messages: list[dict[str, str]],
        response_schema: type[BaseModel] | None = None,
    ) -> dict[str, Any]:
        joined = "\n".join(message.get("content", "") for message in messages).lower()
        schema_name = response_schema.__name__ if response_schema else ""
        if schema_name == "ToolPlan":
            return self._plan(joined)
        if schema_name == "AgentDraft":
            return self._draft(joined)
        return {"answer": "Не удалось сформировать структурированный ответ."}

    def _plan(self, text: str) -> dict[str, Any]:
        if self._is_thanks(text):
            return {
                "tools": [],
                "category": "other",
                "priority": "low",
                "service_name": None,
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        if any(word in text for word in ("дважды", "дубли", "двой", "списал")):
            return {
                "tools": ["check_service_status", "search_knowledge_base"],
                "category": "payments",
                "priority": "high",
                "service_name": "payments",
                "should_create_ticket": True,
                "ticket_topic": "Двойное списание",
                "ticket_description": self._extract_message(text),
            }
        if "403" in text:
            return {
                "tools": ["get_customer_history", "search_knowledge_base"],
                "category": "authentication",
                "priority": "medium",
                "service_name": None,
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        if any(word in text for word in ("парол", "логин", "войти", "авторизац")):
            return {
                "tools": ["search_knowledge_base"],
                "category": "authentication",
                "priority": "medium",
                "service_name": "authentication",
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        if any(word in text for word in ("уведом", "push", "пуш")):
            return {
                "tools": ["check_service_status", "search_knowledge_base"],
                "category": "notifications",
                "priority": "medium",
                "service_name": "notifications",
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        return {
            "tools": ["search_knowledge_base"],
            "category": "other",
            "priority": "medium",
            "service_name": None,
            "should_create_ticket": False,
            "ticket_topic": None,
            "ticket_description": None,
        }

    def _draft(self, text: str) -> dict[str, Any]:
        if self._is_thanks(text):
            return {
                "answer": (
                    "Рад, что всё заработало. "
                    "Если проблема вернётся, напишите нам снова."
                ),
                "category": "other",
                "priority": "low",
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        if any(word in text for word in ("дважды", "дубли", "двой", "списал")):
            return {
                "answer": (
                    "Проверил состояние платежей и материалы базы знаний. Для двойного "
                    "списания нужно зафиксировать обращение, чтобы поддержка проверила "
                    "операции и подготовила возврат при подтверждении ошибки."
                ),
                "category": "payments",
                "priority": "high",
                "should_create_ticket": True,
                "ticket_topic": "Двойное списание",
                "ticket_description": (
                    "Пользователь сообщает о возможном двойном списании."
                ),
            }
        if "403" in text:
            return {
                "answer": (
                    "Ошибка 403 обычно связана с авторизацией или доступом после "
                    "обновления. Попробуйте выйти из аккаунта, войти снова и очистить "
                    "кэш приложения. Если ошибка повторится, стоит создать тикет для "
                    "проверки учётной записи."
                ),
                "category": "authentication",
                "priority": "medium",
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        if any(
            word in text for word in ("парол", "логин", "войти", "авторизац")
        ):
            return {
                "answer": (
                    "Для восстановления пароля используйте ссылку «Забыли пароль?» "
                    "на экране входа. Если письмо не пришло, проверьте спам "
                    "и правильность адреса."
                ),
                "category": "authentication",
                "priority": "medium",
                "should_create_ticket": False,
                "ticket_topic": None,
                "ticket_description": None,
            }
        return {
            "answer": (
                "Мне не хватает подтверждённой информации в базе знаний и истории "
                "обращений, чтобы уверенно решить вопрос. Опишите, пожалуйста, "
                "что именно происходит, "
                "или мы можем создать тикет для поддержки."
            ),
            "category": "other",
            "priority": "medium",
            "should_create_ticket": False,
            "ticket_topic": None,
            "ticket_description": None,
        }

    @staticmethod
    def _is_thanks(text: str) -> bool:
        return any(
            word in text
            for word in ("спасибо", "заработало", "работает", "решено")
        )

    @staticmethod
    def _extract_message(text: str) -> str:
        marker = "сообщение пользователя:"
        if marker in text:
            return text.split(marker, 1)[1].strip()
        return text[:500]


@lru_cache
def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_api_key and settings.llm_base_url:
        logger.info("Using OpenAI-compatible LLM provider with model %s", settings.llm_model)
        return OpenAICompatibleLLMProvider(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    logger.warning("LLM credentials are not configured; using local rule-based fallback")
    return RuleBasedLLMProvider()
