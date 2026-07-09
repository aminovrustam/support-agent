# Support Agent

Пет-проект агентного ассистента для первой линии техподдержки. 

Пользователь пишет сообщение, агент выбирает инструменты, ищет инструкции в базе знаний, смотрит историю обращений, проверяет статус сервиса и при необходимости создаёт тикет.

## Архитектура

- **FastAPI** отдаёт HTTP API: чат, тикеты и health-check.
- **LangGraph** управляет одним Support Agent и последовательностью шагов: планирование инструментов, вызов инструментов, подготовка ответа, создание тикета.
- **SQLite + SQLAlchemy** хранят пользователей и историю тикетов. Это память MVP.
- **ChromaDB + sentence-transformers** дают локальный RAG-поиск по markdown-документам.
- **Streamlit** даёт простой интерфейс для ручной проверки.

## Инструменты агента

- `search_knowledge_base(query, top_k=4)` ищет релевантные чанки документов и возвращает источник, текст и distance.
- `get_customer_history(user_id, limit=5)` возвращает последние обращения пользователя.
- `create_ticket(user_id, topic, description, priority)` сохраняет тикет в SQLite.
- `check_service_status(service_name)` возвращает моковый статус сервиса.

## Установка

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Создайте `.env` на подобии `.env.example`:

Основные переменные:

```bash
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=gpt-4o-mini
```

`LLM_BASE_URL` ожидается в OpenAI-compatible формате, например endpoint с `/v1`. Если `LLM_API_KEY` и `LLM_BASE_URL` пустые, приложение запускается с локальным демо-провайдером.


## Запуск

FastAPI:

```bash
uvicorn app.main:app --reload
```

Streamlit:

```bash
streamlit run streamlit_app.py
```


## Выполняемые функции проекта

- SQLite-модели пользователей и тикетов.
- Индексация markdown-документов в ChromaDB.
- Четыре инструмента агента.
- LangGraph-агент с защитой от создания тикета на благодарность.
- FastAPI endpoints.
- Streamlit-интерфейс.
