from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agent.prompts import (
    DRAFT_SYSTEM_PROMPT,
    PLANNER_SYSTEM_PROMPT,
    draft_user_prompt,
    planner_user_prompt,
)
from app.agent.state import AgentDraft, SupportAgentState, ToolPlan
from app.db.schemas import ChatResponse, Source
from app.llm.provider import LLMProvider, get_llm_provider
from app.rag.vector_store import KnowledgeVectorStore
from app.tools.customer_tool import get_customer_history
from app.tools.rag_tool import search_knowledge_base
from app.tools.status_tool import check_service_status
from app.tools.ticket_tool import create_ticket

logger = logging.getLogger(__name__)

THANKS_MARKERS = (
    "спасибо",
    "благодарю",
    "заработало",
    "всё работает",
    "все работает",
    "решено",
)


@dataclass
class SupportToolContext:
    db: Session | None = None
    vector_store: KnowledgeVectorStore | None = None


class SupportAgent:
    def __init__(
        self,
        llm_provider: LLMProvider | None = None,
        db: Session | None = None,
        vector_store: KnowledgeVectorStore | None = None,
    ) -> None:
        self.llm_provider = llm_provider or get_llm_provider()
        self.tools = SupportToolContext(db=db, vector_store=vector_store)
        self.graph = self._build_graph()

    def run(self, user_id: int, message: str) -> ChatResponse:
        state = self.graph.invoke({"user_id": user_id, "message": message})
        return ChatResponse.model_validate(state["response"])

    def _build_graph(self):
        graph = StateGraph(SupportAgentState)
        graph.add_node("plan", self._plan_node)
        graph.add_node("execute_tools", self._execute_tools_node)
        graph.add_node("draft", self._draft_node)
        graph.add_node("create_ticket", self._create_ticket_node)
        graph.add_node("finalize", self._finalize_node)
        graph.set_entry_point("plan")
        graph.add_edge("plan", "execute_tools")
        graph.add_edge("execute_tools", "draft")
        graph.add_edge("draft", "create_ticket")
        graph.add_edge("create_ticket", "finalize")
        graph.add_edge("finalize", END)
        return graph.compile()

    def _plan_node(self, state: SupportAgentState) -> dict[str, Any]:
        message = state["message"]
        if _is_thanks(message):
            plan = ToolPlan(
                tools=[],
                category="other",
                priority="low",
                should_create_ticket=False,
            )
            return {"plan": plan.model_dump(), "tools_used": []}
        try:
            raw_plan = self.llm_provider.complete_json(
                [
                    {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": planner_user_prompt(state["user_id"], message),
                    },
                ],
                response_schema=ToolPlan,
            )
            plan = ToolPlan.model_validate(raw_plan)
        except Exception as exc:
            logger.warning("LLM tool plan failed; using safe fallback: %s", exc)
            plan = ToolPlan(
                tools=["search_knowledge_base"],
                category="other",
                priority="medium",
            )
        return {"plan": _sanitize_plan(plan, message).model_dump(), "tools_used": []}

    def _execute_tools_node(self, state: SupportAgentState) -> dict[str, Any]:
        plan = ToolPlan.model_validate(state["plan"])
        tools_used = list(state.get("tools_used", []))
        history: list[dict[str, Any]] = []
        knowledge_results: list[dict[str, Any]] = []
        service_status: dict[str, Any] | None = None

        for tool_name in plan.tools:
            try:
                if tool_name == "get_customer_history":
                    history = get_customer_history(state["user_id"], limit=5, db=self.tools.db)
                    tools_used.append(tool_name)
                elif tool_name == "search_knowledge_base":
                    knowledge_results = search_knowledge_base(
                        state["message"],
                        top_k=4,
                        vector_store=self.tools.vector_store,
                    )
                    tools_used.append(tool_name)
                elif tool_name == "check_service_status" and plan.service_name:
                    service_status = check_service_status(plan.service_name)
                    tools_used.append(tool_name)
            except Exception as exc:
                logger.exception("Tool %s failed: %s", tool_name, exc)

        return {
            "history": history,
            "knowledge_results": knowledge_results,
            "service_status": service_status,
            "tools_used": _dedupe(tools_used),
        }

    def _draft_node(self, state: SupportAgentState) -> dict[str, Any]:
        if _is_thanks(state["message"]):
            draft = AgentDraft(
                answer=(
                    "Рад, что всё заработало. "
                    "Если проблема вернётся, напишите нам снова."
                ),
                category="other",
                priority="low",
                should_create_ticket=False,
            )
            return {"draft": draft.model_dump()}
        try:
            raw_draft = self.llm_provider.complete_json(
                [
                    {"role": "system", "content": DRAFT_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": draft_user_prompt(
                            user_id=state["user_id"],
                            message=state["message"],
                            plan=state.get("plan", {}),
                            history=state.get("history", []),
                            knowledge_results=state.get("knowledge_results", []),
                            service_status=state.get("service_status"),
                        ),
                    },
                ],
                response_schema=AgentDraft,
            )
            draft = AgentDraft.model_validate(raw_draft)
        except Exception as exc:
            logger.warning("LLM draft failed; using safe fallback: %s", exc)
            draft = AgentDraft(
                answer=(
                    "Мне не хватает подтверждённой информации, "
                    "чтобы уверенно решить вопрос. "
                    "Могу предложить создать тикет для поддержки."
                ),
                category=state.get("plan", {}).get("category", "other"),
                priority=state.get("plan", {}).get("priority", "medium"),
                should_create_ticket=False,
            )

        plan = ToolPlan.model_validate(state.get("plan", {}))
        if plan.should_create_ticket and not _is_thanks(state["message"]):
            draft.should_create_ticket = True
            draft.ticket_topic = (
                draft.ticket_topic
                or plan.ticket_topic
                or _default_topic(state["message"])
            )
            draft.ticket_description = (
                draft.ticket_description or plan.ticket_description or state["message"]
            )
        if not draft.should_create_ticket and not _has_grounding(state):
            draft.answer = (
                "Мне не хватает подтверждённой информации в базе знаний, "
                "истории обращений или статусах сервисов, чтобы уверенно "
                "ответить. Могу предложить создать тикет для поддержки."
            )
            draft.category = plan.category
            draft.priority = plan.priority
        return {"draft": draft.model_dump()}

    def _create_ticket_node(self, state: SupportAgentState) -> dict[str, Any]:
        draft = AgentDraft.model_validate(state["draft"])
        if not draft.should_create_ticket or _is_thanks(state["message"]):
            return {"ticket_created": False, "ticket_id": None}

        result = create_ticket(
            user_id=state["user_id"],
            topic=draft.ticket_topic or _default_topic(state["message"]),
            description=draft.ticket_description or state["message"],
            priority=draft.priority,
            category=draft.category,
            db=self.tools.db,
        )
        tools_used = _dedupe([*state.get("tools_used", []), "create_ticket"])
        answer = draft.answer
        if str(result["ticket_id"]) not in answer:
            answer = (
                f"{answer}\n\nСоздал тикет #{result['ticket_id']} "
                f"со статусом {result['status']}."
            )
        updated_draft = draft.model_copy(update={"answer": answer})
        return {
            "draft": updated_draft.model_dump(),
            "ticket_created": True,
            "ticket_id": result["ticket_id"],
            "tools_used": tools_used,
        }

    def _finalize_node(self, state: SupportAgentState) -> dict[str, Any]:
        draft = AgentDraft.model_validate(state["draft"])
        sources = [
            Source(title=item["title"], chunk=item["chunk"]).model_dump()
            for item in state.get("knowledge_results", [])
            if item.get("title") and item.get("chunk")
        ]
        response = ChatResponse(
            answer=draft.answer,
            category=draft.category,
            priority=draft.priority,
            ticket_created=state.get("ticket_created", False),
            ticket_id=state.get("ticket_id"),
            sources=sources,
            tools_used=state.get("tools_used", []),
        )
        return {"response": response.model_dump()}


def _sanitize_plan(plan: ToolPlan, message: str) -> ToolPlan:
    if _is_thanks(message):
        return ToolPlan(tools=[], category="other", priority="low", should_create_ticket=False)
    tools = [tool for tool in plan.tools if tool != "create_ticket"]
    return plan.model_copy(update={"tools": _dedupe(tools)})


def _is_thanks(message: str) -> bool:
    text = message.lower()
    return any(marker in text for marker in THANKS_MARKERS)


def _default_topic(message: str) -> str:
    cleaned = " ".join(message.split())
    return cleaned[:80] or "Обращение в поддержку"


def _has_grounding(state: SupportAgentState) -> bool:
    return bool(
        state.get("knowledge_results")
        or state.get("history")
        or state.get("service_status")
    )


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
