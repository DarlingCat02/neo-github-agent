from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request

from app.config import Settings, get_settings
from app.llm_client import LLMClient, LLMServiceError
from app.schemas import HealthResponse, TriageRequest, TriageResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    llm_client = LLMClient(settings)
    app.state.llm_client = llm_client
    logger.info(
        "Started %s (model=%s, base_url=%s)",
        settings.app_name,
        settings.llm_model,
        settings.llm_base_url,
    )
    try:
        yield
    finally:
        await llm_client.close()
        logger.info("LLM client closed.")


def get_llm_client(request: Request) -> LLMClient:
    return request.app.state.llm_client


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Прототип API-сервиса сопровождения заявок (Issues) в GitHub "
        "с подключением к LLM через OpenAI-совместимый API и Structured Output."
    ),
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(
    cfg: Settings = Depends(get_settings),
    llm: LLMClient = Depends(get_llm_client),
) -> HealthResponse:
    """Проверка работоспособности сервиса и доступности LLM-сервера."""
    reachable = await llm.check_health()
    return HealthResponse(
        status="ok" if reachable else "degraded",
        llm_base_url=cfg.llm_base_url,
        llm_model=cfg.llm_model,
        llm_reachable=reachable,
    )


@app.post("/api/v1/triage", response_model=TriageResponse, tags=["Triage"])
async def triage_issue(
    payload: TriageRequest,
    llm: LLMClient = Depends(get_llm_client),
) -> TriageResponse:
    """Анализирует GitHub Issue и возвращает структурированный JSON-вердикт."""
    try:
        return await llm.triage_issue(
            title=payload.title,
            body=payload.body,
            temperature=payload.temperature,
        )
    except LLMServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
