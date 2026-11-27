from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    """Входной запрос на анализ и классификацию GitHub Issue."""

    title: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Заголовок заявки (Issue)",
        examples=["Падает авторизация при длительной работе бота"],
    )
    body: str | None = Field(
        default=None,
        max_length=15000,
        description="Текст описания заявки (может отсутствовать)",
        examples=["Через 30 минут запросы начинают возвращать 401 Unauthorized."],
    )
    temperature: float | None = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="Температура генерации LLM (если не задана, используется DEFAULT_TEMPERATURE)",
        examples=[0.2],
    )


class IssueTriageResult(BaseModel):
    """Структурированный результат анализа заявки от LLM."""

    category: Literal["bug", "enhancement", "question", "documentation"] = Field(
        description="Тип заявки в GitHub"
    )
    priority: Literal["low", "medium", "high", "critical"] = Field(
        description="Приоритет обработки заявки"
    )
    labels: list[str] = Field(
        description="Рекомендуемые метки (labels) для GitHub Issue"
    )
    is_complete: bool = Field(
        description="Достаточно ли информации в заявке для начала работы"
    )
    missing_info: list[str] = Field(
        description="Каких данных не хватает (пустой список, если всего достаточно)"
    )
    reply_comment: str = Field(
        description="Вежливый структурированный ответ пользователю на русском языке"
    )


class TokenUsage(BaseModel):
    """Статистика расхода токенов."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class TriageResponse(BaseModel):
    """HTTP-ответ эндпоинта анализа заявки."""

    model: str
    temperature: float
    result: IssueTriageResult
    usage: TokenUsage | None = None


class HealthResponse(BaseModel):
    """Статус сервиса и доступности LLM-бэкенда."""

    status: Literal["ok", "degraded"]
    llm_base_url: str
    llm_model: str
    llm_reachable: bool
