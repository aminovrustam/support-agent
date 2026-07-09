from __future__ import annotations

import os
from typing import Any

import httpx
import streamlit as st

API_BASE_URL = os.getenv("SUPPORT_API_URL", "http://127.0.0.1:8000")


def _get_json(path: str) -> Any:
    response = httpx.get(f"{API_BASE_URL}{path}", timeout=10)
    response.raise_for_status()
    return response.json()


def _post_json(path: str, payload: dict[str, Any]) -> Any:
    response = httpx.post(f"{API_BASE_URL}{path}", json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


st.set_page_config(page_title="Support Agent MVP", layout="wide")
st.title("Support Agent MVP")

with st.sidebar:
    st.header("Пользователь")
    user_id = st.number_input("user_id", min_value=1, value=1, step=1)
    if st.button("Обновить историю"):
        st.session_state["refresh_history"] = True

message = st.text_area("Сообщение пользователя", height=140)
send = st.button("Отправить", type="primary")

if send and message.strip():
    try:
        result = _post_json("/chat", {"user_id": int(user_id), "message": message.strip()})
        st.session_state["last_result"] = result
        st.session_state["refresh_history"] = True
    except httpx.HTTPStatusError as exc:
        st.error(f"Ошибка API: {exc.response.status_code} {exc.response.text}")
    except httpx.HTTPError as exc:
        st.error(f"Не удалось обратиться к API: {exc}")

result = st.session_state.get("last_result")
if result:
    st.subheader("Ответ агента")
    st.write(result["answer"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Категория", result["category"])
    col2.metric("Приоритет", result["priority"])
    col3.metric("Тикет", "создан" if result["ticket_created"] else "нет")

    if result.get("ticket_id"):
        st.info(f"Создан тикет #{result['ticket_id']}")

    st.subheader("Вызванные инструменты")
    tools = result.get("tools_used") or []
    st.write(", ".join(tools) if tools else "Инструменты не вызывались")

    st.subheader("Источники RAG")
    sources = result.get("sources") or []
    if sources:
        for source in sources:
            with st.expander(source["title"]):
                st.write(source["chunk"])
    else:
        st.write("Источники не использовались")

st.subheader("История обращений")
try:
    tickets = _get_json(f"/users/{int(user_id)}/tickets")
    if tickets:
        for ticket in tickets:
            with st.expander(f"#{ticket['id']} {ticket['topic']}"):
                st.write(f"Статус: {ticket['status']}")
                st.write(f"Категория: {ticket['category']}")
                st.write(f"Приоритет: {ticket['priority']}")
                st.write(ticket["description"])
                if ticket.get("solution"):
                    st.success(ticket["solution"])
    else:
        st.write("У пользователя пока нет обращений")
except httpx.HTTPStatusError as exc:
    st.warning(f"История недоступна: {exc.response.status_code}")
except httpx.HTTPError:
    st.warning("Запустите FastAPI, чтобы увидеть историю обращений")
