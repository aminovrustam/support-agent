from pathlib import Path


def load_markdown_documents(directory: Path) -> list[dict]:
    documents: list[dict] = []
    for path in sorted(directory.glob("*.md")):
        documents.append({"title": path.name, "text": path.read_text(encoding="utf-8")})
    return documents
