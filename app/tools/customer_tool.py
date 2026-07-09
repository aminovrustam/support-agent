from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.repositories import list_user_tickets

logger = logging.getLogger(__name__)


def get_customer_history(
    user_id: int,
    limit: int = 5,
    db: Session | None = None,
) -> list[dict[str, Any]]:
    logger.info("Tool called: get_customer_history user_id=%s limit=%s", user_id, limit)
    own_session = db is None
    session = db or SessionLocal()
    try:
        tickets = list_user_tickets(session, user_id=user_id, limit=limit)
        return [
            {
                "topic": ticket.topic,
                "description": ticket.description,
                "status": ticket.status,
                "solution": ticket.solution,
                "created_at": ticket.created_at.isoformat(),
            }
            for ticket in tickets
        ]
    finally:
        if own_session:
            session.close()
