from __future__ import annotations

import logging

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI

from app.config import Settings
from app.schemas import IssueTriageResult, TokenUsage, TriageResponse

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Ты — AI-агент сопровождения заявок (Issues) в GitHub-репозитории. "
    "Проанализируй заголовок и описание заявки, классифицируй её, оцени полноту "
    "предоставленных данных и подготовь вежливый, конструктивный комментарий на русском языке. "
    "Верни результат строго в соответствии с заданной JSON-схемой."
)


class LLMServiceError(Exception):
    """Ошибка взаимодействия с OpenAI-совместимым API."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMClient:
    """Асинхронный клиент для работы с OpenAI-совместимым LLM API."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout_seconds,
        )

    async def close(self) -> None:
        await self._client.close()

    async def check_health(self) -> bool:
        """Проверяет доступность OpenAI-совместимого сервера."""
        try:
            await self._client.models.list()
            return True
        except Exception as exc:
            logger.warning("LLM healthcheck failed: %s", exc)
            return False

    async def triage_issue(
        self,
        title: str,
        body: str | None,
        temperature: float | None = None,
    ) -> TriageResponse:
        """Отправляет заявку в LLM и возвращает валидированный Structured Output."""
        effective_temp = (
            self._settings.default_temperature if temperature is None else temperature
        )
        normalized_body = (body or "").strip() or "(описание отсутствует)"
        user_prompt = f"Заголовок: {title.strip()}\nОписание:\n{normalized_body}"

        try:
            completion = await self._client.beta.chat.completions.parse(
                model=self._settings.llm_model,
                temperature=effective_temp,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                response_format=IssueTriageResult,
            )
        except APITimeoutError as exc:
            logger.error("LLM request timed out: %s", exc)
            raise LLMServiceError("Превышено время ожидания ответа от LLM.", status_code=504) from exc
        except APIConnectionError as exc:
            logger.error("LLM connection error: %s", exc)
            raise LLMServiceError(
                "Не удалось подключиться к LLM-серверу. Проверьте, запущен ли LM Studio / провайдер.",
                status_code=502,
            ) from exc
        except APIStatusError as exc:
            logger.error("LLM API returned error %s: %s", exc.status_code, exc.message)
            raise LLMServiceError(
                f"LLM-сервер вернул ошибку ({exc.status_code}).",
                status_code=502,
            ) from exc

        parsed = completion.choices[0].message.parsed
        if parsed is None:
            raise LLMServiceError("Модель вернула пустой или невалидный структурированный ответ.", status_code=502)

        usage = None
        if completion.usage is not None:
            usage = TokenUsage(
                prompt_tokens=completion.usage.prompt_tokens,
                completion_tokens=completion.usage.completion_tokens,
                total_tokens=completion.usage.total_tokens,
            )

        return TriageResponse(
            model=self._settings.llm_model,
            temperature=effective_temp,
            result=parsed,
            usage=usage,
        )
