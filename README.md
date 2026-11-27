# GitHub Issue Triage Agent API

HTTP-сервис на **FastAPI** для автоматического анализа и сопровождения заявок (GitHub Issues) с использованием LLM через **OpenAI-совместимый API** (LM Studio / Ollama / vLLM / OpenRouter) и механизма **Structured Output** (Pydantic).

## Стек
- **Python 3.11+**
- **FastAPI** + **Uvicorn**
- **OpenAI Python SDK** (`AsyncOpenAI` + `beta.chat.completions.parse`)
- **Pydantic v2** & **pydantic-settings**
- **Pytest**

## Структура проекта
```text
app/
├── __init__.py
├── config.py       # Конфигурация через pydantic-settings (.env)
├── schemas.py      # Pydantic-схемы запросов и Structured Output ответов
├── llm_client.py   # Асинхронный клиент OpenAI-совместимого API
└── main.py         # FastAPI-приложение, lifespan, роуты /health и /api/v1/triage
tests/
└── test_api.py     # Модульные и API-тесты с подменой зависимостей
```

## Быстрый старт

1. Создайте и активируйте виртуальное окружение, установите зависимости:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Скопируйте `.env.example` в `.env` и укажите параметры вашего OpenAI-совместимого сервера (по умолчанию настроен на локальный **LM Studio**):
   ```env
   LLM_BASE_URL=http://localhost:1234/v1
   LLM_API_KEY=lm-studio
   LLM_MODEL=gemma-4-12b-coder-fable
   DEFAULT_TEMPERATURE=0.2
   ```

3. Запустите локальный сервер в **LM Studio** (вкладка **Developer → Start Server**, порт `1234`) и поднимите API:
   ```powershell
   uvicorn app.main:app --reload
   ```

4. Откройте интерактивную документацию Swagger UI:
   - `http://127.0.0.1:8000/docs`

## Пример запроса

```bash
curl -X POST http://127.0.0.1:8000/api/v1/triage \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Падает авторизация при длительной работе бота",
    "body": "Через 30 минут запросы начинают падать с 401. Логи приложу позже.",
    "temperature": 0.2
  }'
```

## Запуск тестов

```powershell
pytest -v
```
