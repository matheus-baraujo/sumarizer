from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SESSIONS_DIR = PROJECT_ROOT / "sessions"
CACHE_DIR = PROJECT_ROOT / ".cache"


def _load_env() -> None:
    for name in (".env.local", ".env"):
        path = PROJECT_ROOT / name
        if path.exists():
            load_dotenv(path, override=False)


_load_env()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env.local", PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    hf_token: str = Field(default="", alias="HF_TOKEN")
    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434", alias="OLLAMA_BASE_URL"
    )
    ollama_model: str = Field(default="llama3.1:8b", alias="OLLAMA_MODEL")
    whisper_model: str = Field(default="medium", alias="WHISPER_MODEL")
    device: str = Field(default="cpu", alias="DEVICE")
    compute_type: str = Field(default="int8", alias="COMPUTE_TYPE")
    language: str = Field(default="auto", alias="LANGUAGE")
    batch_size: int = Field(default=4, alias="BATCH_SIZE")
    min_speakers: int = Field(default=2, alias="MIN_SPEAKERS")
    max_speakers: int = Field(default=6, alias="MAX_SPEAKERS")
    hf_home: Path = Field(default=CACHE_DIR / "huggingface", alias="HF_HOME")
    torch_home: Path = Field(default=CACHE_DIR / "torch", alias="TORCH_HOME")

    @field_validator("ollama_base_url")
    @classmethod
    def enforce_local_ollama(cls, value: str) -> str:
        normalized = value.rstrip("/")
        if not normalized.startswith(("http://127.0.0.1", "http://localhost")):
            raise ValueError("Ollama must run locally (127.0.0.1 or localhost only)")
        return normalized

    def apply_cache_env(self) -> None:
        os.environ.setdefault("HF_HOME", str(self.hf_home.resolve()))
        os.environ.setdefault("TORCH_HOME", str(self.torch_home.resolve()))
        os.environ.setdefault("XDG_CACHE_HOME", str(CACHE_DIR.resolve()))
        self.hf_home.mkdir(parents=True, exist_ok=True)
        self.torch_home.mkdir(parents=True, exist_ok=True)
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.apply_cache_env()
    return settings
