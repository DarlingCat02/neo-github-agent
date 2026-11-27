from __future__ import annotations

from fastapi.testclient import TestClient

from app.llm_client import LLMServiceError
from app.main import app, get_llm_client
from app.schemas import IssueTriageResult, TokenUsage, TriageResponse


class FakeLLMClient:
    def __init__(self, reachable: bool = True, fail: bool = False) -> None:
        self.reachable = reachable
        self.fail = fail
        self.last_call: dict | None = None

    async def check_health(self) -> bool:
        return self.reachable

    async def triage_issue(
        self,
        title: str,
        body: str | None,
        temperature: float | None = None,
    ) -> TriageResponse:
        self.last_call = {"title": title, "body": body, "temperature": temperature}
        if self.fail:
            raise LLMServiceError("Upstream LLM error", status_code=502)
        return TriageResponse(
            model="test-model",
            temperature=0.2 if temperature is None else temperature,
            result=IssueTriageResult(
                category="bug",
                priority="high",
                labels=["bug", "needs-info"],
                is_complete=False,
                missing_info=["версия Python"],
                reply_comment="Спасибо за обращение! Уточните версию Python.",
            ),
            usage=TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150),
        )


def test_health_ok() -> None:
    fake = FakeLLMClient(reachable=True)
    app.dependency_overrides[get_llm_client] = lambda: fake
    try:
        with TestClient(app) as client:
            resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["llm_reachable"] is True
    finally:
        app.dependency_overrides.clear()


def test_health_degraded() -> None:
    fake = FakeLLMClient(reachable=False)
    app.dependency_overrides[get_llm_client] = lambda: fake
    try:
        with TestClient(app) as client:
            resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "degraded"
        assert data["llm_reachable"] is False
    finally:
        app.dependency_overrides.clear()


def test_triage_forwards_temperature_and_returns_valid_json() -> None:
    fake = FakeLLMClient()
    app.dependency_overrides[get_llm_client] = lambda: fake
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/api/v1/triage",
                json={
                    "title": "Ошибка 401 при запуске",
                    "body": None,
                    "temperature": 0.7,
                },
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["temperature"] == 0.7
        assert data["result"]["category"] == "bug"
        assert data["result"]["is_complete"] is False
        assert fake.last_call == {
            "title": "Ошибка 401 при запуске",
            "body": None,
            "temperature": 0.7,
        }
    finally:
        app.dependency_overrides.clear()


def test_triage_validation_error_on_invalid_temperature() -> None:
    fake = FakeLLMClient()
    app.dependency_overrides[get_llm_client] = lambda: fake
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/api/v1/triage",
                json={"title": "Валидный заголовок", "temperature": 3.5},
            )
        assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_triage_upstream_error_returns_502() -> None:
    fake = FakeLLMClient(fail=True)
    app.dependency_overrides[get_llm_client] = lambda: fake
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/api/v1/triage",
                json={"title": "Ошибка при старте"},
            )
        assert resp.status_code == 502
    finally:
        app.dependency_overrides.clear()
