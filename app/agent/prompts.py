from __future__ import annotations

import json
from typing import Any


PLANNER_SYSTEM_PROMPT = """
Ты Support Agent. Выбери, какие инструменты нужны
для обработки сообщения.
Доступные инструменты:
- search_knowledge_base: искать инструкции в базе знаний.
- get_customer_history: смотреть последние обращения пользователя.
- check_service_status: проверять статус сервиса.
- create_ticket: создавать тикет, если вопрос нельзя решить сразу
  или есть финансовый риск.

Не создавай тикет на благодарность, подтверждение решения
или фразу о том, что всё работает.
Верни только JSON.
""".strip()


DRAFT_SYSTEM_PROMPT = """
Ты Support Agent. Сформируй финальный ответ только на основе
сообщения пользователя, истории, базы знаний и статусов сервисов.
Не придумывай факты. Если данных недостаточно,
скажи это прямо и предложи создать тикет.
Верни только JSON.
""".strip()


def planner_user_prompt(user_id: int, message: str) -> str:
    return f"User id: {user_id}\nСообщение пользователя: {message}"


def draft_user_prompt(
    user_id: int,
    message: str,
    plan: dict[str, Any],
    history: list[dict[str, Any]],
    knowledge_results: list[dict[str, Any]],
    service_status: dict[str, Any] | None,
) -> str:
    payload = {
        "user_id": user_id,
        "message": message,
        "tool_plan": plan,
        "customer_history": history,
        "knowledge_base_results": knowledge_results,
        "service_status": service_status,
    }
    return "Инструментальные данные JSON:\n" + json.dumps(
        payload,
        ensure_ascii=False,
        indent=2,
    )
