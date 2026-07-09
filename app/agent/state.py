from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict

from pydantic import BaseModel, Field

from app.db.schemas import Category, Priority

ToolName = Literal[
    "search_knowledge_base",
    "get_customer_history",
    "create_ticket",
    "check_service_status",
]


class ToolPlan(BaseModel):
    tools: list[ToolName] = Field(default_factory=list)
    category: Category = "other"
    priority: Priority = "medium"
    service_name: Literal["authentication", "payments", "mobile_app", "notifications"] | None = None
    should_create_ticket: bool = False
    ticket_topic: str | None = None
    ticket_description: str | None = None


class AgentDraft(BaseModel):
    answer: str
    category: Category = "other"
    priority: Priority = "medium"
    should_create_ticket: bool = False
    ticket_topic: str | None = None
    ticket_description: str | None = None


class SupportAgentState(TypedDict):
    user_id: int
    message: str
    plan: NotRequired[dict[str, Any]]
    history: NotRequired[list[dict[str, Any]]]
    knowledge_results: NotRequired[list[dict[str, Any]]]
    service_status: NotRequired[dict[str, Any] | None]
    draft: NotRequired[dict[str, Any]]
    tools_used: NotRequired[list[str]]
    ticket_created: NotRequired[bool]
    ticket_id: NotRequired[int | None]
    response: NotRequired[dict[str, Any]]
