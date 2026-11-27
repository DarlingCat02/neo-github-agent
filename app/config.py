from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения, загружаемая из переменных окружения и .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "GitHub Issue Triage Agent API"
    app_version: str = "0.1.0"

    llm_base_url: str = Field(
        default="http://localhost:1234/v1",
        description="Base URL OpenAI-совместимого API (LM Studio, Ollama, vLLM, OpenRouter)",
    )
    llm_api_key: str = Field(
        default="lm-studio",
        description="API ключ для OpenAI-совместимого провайдера",
    )
    llm_model: str = Field(
        default="gemma-4-12b-coder-fable",
        description="Идентификатор модели в OpenAI-совместимом API",
    )
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    default_temperature: float = Field(default=0.2, ge=0.0, le=2.0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
