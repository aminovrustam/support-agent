from __future__ import annotations

import hashlib
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import get_settings
from app.rag.loader import load_markdown_documents
from app.rag.splitter import split_text
from app.rag.vector_store import KnowledgeVectorStore


def main() -> None:
    settings = get_settings()
    documents = load_markdown_documents(settings.knowledge_base_path)
    chunks: list[dict] = []
    for document in documents:
        for index, chunk in enumerate(
            split_text(document["text"], settings.chunk_size, settings.chunk_overlap)
        ):
            raw_id = f"{document['title']}:{index}:{chunk}".encode("utf-8")
            digest = hashlib.sha1(raw_id).hexdigest()
            chunks.append(
                {
                    "id": digest,
                    "text": chunk,
                    "metadata": {
                        "title": document["title"],
                        "chunk_index": index,
                    },
                }
            )

    store = KnowledgeVectorStore(
        persist_path=settings.chroma_path,
        collection_name=settings.collection_name,
        reset_collection=True,
    )
    store.add_chunks(chunks)
    print(f"Indexed {len(chunks)} chunks from {len(documents)} documents.")


if __name__ == "__main__":
    main()
