from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Ticket, User


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def create_user(db: Session, name: str, email: str) -> User:
    user = User(name=name, email=email)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def upsert_user(db: Session, user_id: int, name: str, email: str) -> User:
    user = db.get(User, user_id)
    if user:
        user.name = name
        user.email = email
    else:
        user = User(id=user_id, name=name, email=email)
        db.add(user)
    db.commit()
    db.refresh(user)
    return user


def list_user_tickets(db: Session, user_id: int, limit: int | None = None) -> list[Ticket]:
    query = (
        select(Ticket)
        .where(Ticket.user_id == user_id)
        .order_by(Ticket.created_at.desc(), Ticket.id.desc())
    )
    if limit:
        query = query.limit(limit)
    return list(db.scalars(query).all())


def get_ticket(db: Session, ticket_id: int) -> Ticket | None:
    return db.get(Ticket, ticket_id)


def create_ticket_record(
    db: Session,
    user_id: int,
    topic: str,
    description: str,
    priority: str,
    category: str = "other",
    status: str = "open",
    solution: str | None = None,
) -> Ticket:
    ticket = Ticket(
        user_id=user_id,
        topic=topic,
        description=description,
        category=category,
        priority=priority,
        status=status,
        solution=solution,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def ticket_exists(db: Session, user_id: int, topic: str, description: str) -> bool:
    query = (
        select(Ticket.id)
        .where(Ticket.user_id == user_id)
        .where(Ticket.topic == topic)
        .where(Ticket.description == description)
        .limit(1)
    )
    return db.scalar(query) is not None
