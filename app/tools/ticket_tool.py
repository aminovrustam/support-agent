from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.repositories import create_ticket_record, get_user
from app.db.schemas import ALLOWED_CATEGORIES, ALLOWED_PRIORITIES

logger = logging.getLogger(__name__)


def create_ticket(
    user_id: int,
    topic: str,
    description: str,
    priority: str,
    category: str = "other",
    db: Session | None = None,
) -> dict[str, Any]:
    logger.info(
        "Tool called: create_ticket user_id=%s priority=%s category=%s",
        user_id,
        priority,
        category,
    )
    normalized_priority = priority.strip().lower()
    normalized_category = category.strip().lower()
    if normalized_priority not in ALLOWED_PRIORITIES:
        raise ValueError(f"Unsupported priority: {priority}")
    if normalized_category not in ALLOWED_CATEGORIES:
        normalized_category = "other"
    if not topic.strip():
        raise ValueError("Ticket topic cannot be empty")
    if not description.strip():
        raise ValueError("Ticket description cannot be empty")

    own_session = db is None
    session = db or SessionLocal()
    try:
        if get_user(session, user_id) is None:
            raise ValueError(f"User {user_id} not found")
        ticket = create_ticket_record(
            session,
            user_id=user_id,
            topic=topic.strip()[:200],
            description=description.strip(),
            priority=normalized_priority,
            category=normalized_category,
            status="open",
        )
        return {
            "ticket_id": ticket.id,
            "status": ticket.status,
            "priority": ticket.priority,
            "category": ticket.category,
        }
    finally:
        if own_session:
            session.close()
