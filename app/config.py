from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "Support Agent MVP"
    api_host: str = Field(default="127.0.0.1", validation_alias="API_HOST")
    api_port: int = Field(default=8000, validation_alias="API_PORT")
    database_url: str = Field(
        default=f"sqlite:///{BASE_DIR / 'data' / 'support.db'}",
        validation_alias="DATABASE_URL",
    )
    chroma_path: Path = Field(
        default=BASE_DIR / "data" / "chroma",
        validation_alias="CHROMA_PATH",
    )
    knowledge_base_path: Path = Field(
        default=BASE_DIR / "data" / "knowledge_base",
        validation_alias="KNOWLEDGE_BASE_PATH",
    )
    embedding_model_name: str = Field(
        default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        validation_alias="EMBEDDING_MODEL_NAME",
    )
    chunk_size: int = Field(default=900, validation_alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=160, validation_alias="CHUNK_OVERLAP")
    collection_name: str = Field(
        default="support_knowledge_base",
        validation_alias="CHROMA_COLLECTION_NAME",
    )
    llm_api_key: str | None = Field(default=None, validation_alias="LLM_API_KEY")
    llm_base_url: str | None = Field(default=None, validation_alias="LLM_BASE_URL")
    llm_model: str = Field(default="gpt-4o-mini", validation_alias="LLM_MODEL")
    llm_timeout_seconds: float = Field(default=30.0, validation_alias="LLM_TIMEOUT_SECONDS")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
