"""Runtime settings loaded from the environment and the project .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_embed_model: str = "nomic-embed-text"
    data_dir: str = ""
    top_k: int = 6
    chunk_size: int = 1200
    chunk_overlap: int = 200
    study_chunk_limit: int = 12
    max_upload_bytes: int = 40 * 1024 * 1024
    max_pages: int = 400
    embed_batch_size: int = 16

    def resolved_data_dir(self) -> Path:
        if self.data_dir.strip():
            return Path(self.data_dir).expanduser()
        return ROOT / "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
