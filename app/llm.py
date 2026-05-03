from openai import AsyncOpenAI

from app.settings import settings


def openrouter_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.openai_api_key.strip(),
        base_url=settings.openai_base_url,
        timeout=settings.llm_timeout_seconds,
        default_headers={
            "HTTP-Referer": "http://localhost:8000",
            "X-Title": "Helix SROP Assignment",
        },
    )
