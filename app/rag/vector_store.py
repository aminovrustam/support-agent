from pathlib import Path
from typing import Any

import chromadb

from app.config import get_settings
from app.rag.embeddings import get_embedding_function


class KnowledgeVectorStore:
    def __init__(
        self,
        persist_path: Path | None = None,
        collection_name: str | None = None,
        embedding_function: Any | None = None,
        reset_collection: bool = False,
    ) -> None:
        settings = get_settings()
        self.collection_name = collection_name or settings.collection_name
        self.embedding_function = embedding_function or get_embedding_function()
        self.client = chromadb.PersistentClient(path=str(persist_path or settings.chroma_path))
        if reset_collection:
            self._delete_collection_if_exists()
        self.collection = self._get_or_create_collection()

    def reset(self) -> None:
        self._delete_collection_if_exists()
        self.collection = self._get_or_create_collection()

    def _delete_collection_if_exists(self) -> None:
        try:
            self.client.delete_collection(self.collection_name)
        except Exception:
            pass

    def _get_or_create_collection(self) -> Any:
        return self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_function,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: list[dict[str, Any]]) -> None:
        if not chunks:
            return
        self.collection.add(
            ids=[chunk["id"] for chunk in chunks],
            documents=[chunk["text"] for chunk in chunks],
            metadatas=[chunk["metadata"] for chunk in chunks],
        )

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        result = self.collection.query(query_texts=[query], n_results=top_k)
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        rows: list[dict] = []
        for document, metadata, distance in zip(documents, metadatas, distances, strict=False):
            rows.append(
                {
                    "chunk": document,
                    "title": metadata.get("title", "unknown"),
                    "distance": float(distance),
                }
            )
        return rows

    def count(self) -> int:
        return self.collection.count()
