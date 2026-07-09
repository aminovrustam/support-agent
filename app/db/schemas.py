from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Category = Literal[
    "authentication",
    "payments",
    "mobile_app",
    "notifications",
    "account",
    "other",
]
Priority = Literal["low", "medium", "high", "critical"]
TicketStatus = Literal["open", "in_progress", "resolved", "closed"]

ALLOWED_CATEGORIES = {
    "authentication",
    "payments",
    "mobile_app",
    "notifications",
    "account",
    "other",
}
ALLOWED_PRIORITIES = {"low", "medium", "high", "critical"}
ALLOWED_TICKET_STATUSES = {"open", "in_progress", "resolved", "closed"}


class ChatRequest(BaseModel):
    user_id: int
    message: str = Field(min_length=1)


class Source(BaseModel):
    title: str
    chunk: str


class ChatResponse(BaseModel):
    answer: str
    category: Category = "other"
    priority: Priority = "medium"
    ticket_created: bool = False
    ticket_id: int | None = None
    sources: list[Source] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)


class TicketCreate(BaseModel):
    user_id: int
    topic: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    category: Category = "other"
    priority: Priority = "medium"

    @field_validator("topic", "description", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class UserRead(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketRead(BaseModel):
    id: int
    user_id: int
    topic: str
    description: str
    category: Category
    priority: Priority
    status: TicketStatus
    solution: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HealthResponse(BaseModel):
    app: str
    database: str
    vector_store: str
