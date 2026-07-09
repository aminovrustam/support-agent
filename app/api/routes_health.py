from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.database import get_db
from app.db.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    database_status = "ok"
    vector_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        database_status = f"error: {exc}"

    try:
        import chromadb

        client = chromadb.PersistentClient(path=str(settings.chroma_path))
        collections = client.list_collections()
        collection_names = [
            item.name if hasattr(item, "name") else str(item)
            for item in collections
        ]
        if settings.collection_name not in collection_names:
            vector_status = "ok (not indexed)"
        else:
            collection = client.get_collection(settings.collection_name)
            vector_status = f"ok ({collection.count()} chunks)"
    except Exception as exc:
        vector_status = f"error: {exc}"

    return HealthResponse(
        app=settings.app_name,
        database=database_status,
        vector_store=vector_status,
    )
