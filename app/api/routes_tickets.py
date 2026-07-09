from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories import get_ticket, get_user, list_user_tickets
from app.db.schemas import TicketRead

router = APIRouter(tags=["tickets"])


@router.get("/users/{user_id}/tickets", response_model=list[TicketRead])
def user_tickets(user_id: int, db: Session = Depends(get_db)) -> list[TicketRead]:
    if get_user(db, user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")
    return list_user_tickets(db, user_id=user_id)


@router.get("/tickets/{ticket_id}", response_model=TicketRead)
def ticket_detail(ticket_id: int, db: Session = Depends(get_db)) -> TicketRead:
    ticket = get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket
