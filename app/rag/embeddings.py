from functools import lru_cache
import logging
from typing import Any

from sentence_transformers import SentenceTransformer

from app.config import get_settings

logger = logging.getLogger(__name__)


class LocalEmbeddingFunction:
    def __init__(self, model_name: str | None = None) -> None:
        settings = get_settings()
        self.model_name = model_name or settings.embedding_model_name
        try:
            self.model = SentenceTransformer(self.model_name)
        except Exception as exc:
            logger.warning(
                "Could not load embedding model online, retrying local cache: %s",
                exc,
            )
            self.model = SentenceTransformer(
                self.model_name,
                local_files_only=True,
            )

    def __call__(self, input: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(input, normalize_embeddings=True)
        return embeddings.tolist()

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self(input)

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self(input)

    @staticmethod
    def name() -> str:
        return "local_sentence_transformers"

    def is_legacy(self) -> bool:
        return False

    def get_config(self) -> dict[str, Any]:
        return {"model_name": self.model_name}

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "LocalEmbeddingFunction":
        return LocalEmbeddingFunction(model_name=config.get("model_name"))

    def default_space(self) -> str:
        return "cosine"

    def supported_spaces(self) -> list[str]:
        return ["cosine"]


@lru_cache
def get_embedding_function() -> LocalEmbeddingFunction:
    return LocalEmbeddingFunction()
