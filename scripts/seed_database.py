from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db.database import SessionLocal, init_db
from app.db.repositories import create_ticket_record, ticket_exists, upsert_user


USERS = [
    (1, "Анна Иванова", "anna@example.com"),
    (2, "Павел Смирнов", "pavel@example.com"),
    (3, "Мария Кузнецова", "maria@example.com"),
]

TICKETS = [
    {
        "user_id": 1,
        "topic": "Ошибка авторизации 403",
        "description": (
            "После смены пароля пользователь видел 403 "
            "при входе в мобильное приложение."
        ),
        "category": "authentication",
        "priority": "medium",
        "status": "resolved",
        "solution": (
            "Пользователь перелогинился, очистил кэш приложения "
            "и повторно подтвердил сессию."
        ),
    },
    {
        "user_id": 1,
        "topic": "Не пришло письмо восстановления",
        "description": (
            "Письмо восстановления пароля не отображалось во входящих."
        ),
        "category": "authentication",
        "priority": "low",
        "status": "closed",
        "solution": (
            "Письмо найдено в папке спам, домен отправителя "
            "добавлен в доверенные."
        ),
    },
    {
        "user_id": 2,
        "topic": "Платеж ожидает подтверждения",
        "description": (
            "Оплата заказа находилась в статусе ожидания более 20 минут."
        ),
        "category": "payments",
        "priority": "medium",
        "status": "resolved",
        "solution": (
            "Платеж подтвердился после повторной проверки статуса "
            "у провайдера."
        ),
    },
]


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        for user_id, name, email in USERS:
            upsert_user(db, user_id=user_id, name=name, email=email)
        for item in TICKETS:
            if not ticket_exists(db, item["user_id"], item["topic"], item["description"]):
                create_ticket_record(db, **item)
        print("Seed data is ready.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
