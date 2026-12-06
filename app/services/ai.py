"""Provider-neutral client for OpenAI-compatible text chat APIs."""

import asyncio
import math
from time import perf_counter
from uuid import uuid4

import httpx

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.logging import logger
from app.services.answer_format import add_missing_step_titles
from app.services.terms import get_system_prompt


def _build_messages(
    question: str, history: list[tuple[str, str]], context_turns: int
) -> list[dict[str, str]]:
    """History must contain completed Q/A pairs in oldest-to-newest order."""
    recent = history[-context_turns:] if context_turns else []
    messages: list[dict[str, str]] = [
        {"role": "system", "content": get_system_prompt(question, recent)}
    ]
    for previous_question, previous_answer in recent:
        messages.append({"role": "user", "content": previous_question})
        # 예전에 제목 없이 저장된 답변도 정리해서 보내 형식이 따라 퍼지지 않게 한다.
        messages.append({"role": "assistant", "content": add_missing_step_titles(previous_answer)})
    messages.append({"role": "user", "content": question})
    return messages


def _endpoint(settings: Settings) -> httpx.URL:
    """Only configured HTTPS endpoints; never accept a URL from a chat request."""
    if not all(value.strip() for value in (
        settings.ai_api_key, settings.ai_base_url, settings.ai_model
    )):
        raise ValueError("missing AI configuration")
    if not math.isfinite(settings.ai_timeout_seconds) or settings.ai_timeout_seconds <= 0:
        raise ValueError("invalid timeout")
    if settings.ai_context_turns < 0:
        raise ValueError("invalid context size")
    base = httpx.URL(settings.ai_base_url.strip())
    if base.scheme != "https" or not base.host or base.username or base.password or base.query or base.fragment:
        raise ValueError("invalid AI base URL")
    path = base.path.rstrip("/")
    if not path.endswith("/chat/completions"):
        path += "/chat/completions"
    return base.copy_with(path=path)


def _make_client(timeout: float) -> httpx.AsyncClient:
    # Do not follow redirects: the API key must stay with the configured provider.
    return httpx.AsyncClient(timeout=timeout, follow_redirects=False)


async def generate_answer(
    question: str, history: list[tuple[str, str]], *, user_id: int | None = None
) -> str:
    """Call the provider; user_id is optional for direct/internal calls and used only in logs."""
    request_id = uuid4().hex
    started = perf_counter()

    def elapsed_ms() -> int:
        return int((perf_counter() - started) * 1000)

    def failure(reason: str, status: int | None = None) -> None:
        # Do not log headers, secrets, questions, answers or raw provider errors.
        logger.warning(
            "ai_call_failure user_id=%s request_id=%s reason=%s upstream_status=%s latency_ms=%s",
            user_id, request_id, reason, status, elapsed_ms(),
        )

    try:
        settings = get_settings()
        endpoint = _endpoint(settings)
    except (ValueError, httpx.InvalidURL):
        failure("invalid_config")
        raise AppError(502, "AI_ERROR", "AI 서비스 설정을 확인해 주세요.") from None

    try:
        messages = _build_messages(question, history, settings.ai_context_turns)
    except (OSError, ValueError):
        failure("glossary_unavailable")
        raise AppError(502, "AI_ERROR", "용어 학습 서비스 설정을 확인해 주세요.") from None

    payload = {"model": settings.ai_model.strip(), "messages": messages}
    logger.info(
        "ai_provider_call_start user_id=%s request_id=%s system_prompt_chars=%s",
        user_id, request_id, len(messages[0]["content"]),
    )
    try:
        # httpx limits individual I/O phases; asyncio also limits total wall time.
        async with asyncio.timeout(settings.ai_timeout_seconds):
            async with _make_client(settings.ai_timeout_seconds) as client:
                response = await client.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {settings.ai_api_key.strip()}"},
                    json=payload,
                )
                response.raise_for_status()
        result = response.json()
        answer = result["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("empty or non-text answer")
    except (TimeoutError, httpx.TimeoutException):
        failure("timeout")
        raise AppError(504, "AI_TIMEOUT", "현재 응답이 지연되고 있어요. 잠시 후 다시 시도해 주세요.") from None
    except httpx.HTTPStatusError as exc:
        failure("upstream_http_error", exc.response.status_code)
        raise AppError(502, "AI_ERROR", "AI 응답을 받지 못했습니다. 잠시 후 다시 시도해 주세요.") from None
    except httpx.HTTPError:
        failure("network_error")
        raise AppError(502, "AI_ERROR", "AI 서비스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.") from None
    except (ValueError, KeyError, IndexError, TypeError):
        failure("invalid_response")
        raise AppError(502, "AI_ERROR", "AI 응답 형식이 올바르지 않습니다. 잠시 후 다시 시도해 주세요.") from None

    logger.info("ai_provider_call_success user_id=%s request_id=%s latency_ms=%s", user_id, request_id, elapsed_ms())
    # Usage is optional on OpenAI-compatible providers; never log raw responses.
    usage = result.get("usage")
    if isinstance(usage, dict):
        counts = {key: usage.get(key) for key in ("prompt_tokens", "completion_tokens", "total_tokens")}
        detail = " ".join(f"{key}={value}" for key, value in counts.items()
                          if type(value) is int and value >= 0)
        if detail:
            logger.info("ai_provider_usage user_id=%s request_id=%s %s", user_id, request_id, detail)
    return add_missing_step_titles(answer.strip())
