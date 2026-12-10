import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import CurrentUser, get_current_user
from app.core.config import Settings
from app.core.errors import AppError
from app.db.database import Base, get_db
from app.db.models import ChatSession, User
from app.main import app
from app.services import ai
from app.services.terms import get_system_prompt


def configure(monkeypatch, handler, **overrides):
    values = {
        "ai_api_key": "test-secret-not-a-real-key",
        "ai_base_url": "https://example.test/v1",
        "ai_model": "test-model",
        "ai_timeout_seconds": 2,
        "ai_context_turns": 2,
        **overrides,
    }
    settings = Settings(_env_file=None, **values)
    monkeypatch.setattr(ai, "get_settings", lambda: settings)
    monkeypatch.setattr(ai, "_make_client", lambda timeout: httpx.AsyncClient(
        transport=httpx.MockTransport(handler), timeout=timeout, follow_redirects=False
    ))
    return settings


def success_response():
    return httpx.Response(200, json={"choices": [{"message": {"content": " 정상 응답 "}}]})


@pytest.mark.parametrize("base,model", [
    ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    ("https://api.groq.com/openai/v1/", "another-groq-model"),
    ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-example"),
    ("https://openrouter.ai/api/v1", "provider/example-model:free"),
    ("https://api.openai.com/v1/chat/completions", "openai-example"),
])
def test_provider_and_model_switch(monkeypatch, base, model):
    def handler(request):
        expected = base.rstrip("/")
        if not expected.endswith("/chat/completions"):
            expected += "/chat/completions"
        assert str(request.url) == expected
        assert request.method == "POST"
        assert request.headers["authorization"] == "Bearer test-secret-not-a-real-key"
        payload = json.loads(request.content)
        assert payload["model"] == model
        assert payload["messages"] == [
            {"role": "system", "content": get_system_prompt("안녕")},
            {"role": "user", "content": "안녕"},
        ]
        return success_response()

    configure(monkeypatch, handler, ai_base_url=base, ai_model=model)
    assert asyncio.run(ai.generate_answer("안녕", [])) == "정상 응답"


@pytest.mark.parametrize("turns", [0, 2])
def test_context_limit_and_order(monkeypatch, turns):
    history = [("old-q", "old-a"), ("q1", "a1"), ("q2", "a2")]

    def handler(request):
        messages = json.loads(request.content)["messages"]
        expected = [{"role": "system", "content": get_system_prompt(
            "new question", history[-turns:] if turns else []
        )}]
        if turns:
            expected += [
                {"role": "user", "content": "q1"},
                {"role": "assistant", "content": "a1"},
                {"role": "user", "content": "q2"},
                {"role": "assistant", "content": "a2"},
            ]
        expected.append({"role": "user", "content": "new question"})
        assert messages == expected
        return success_response()

    configure(monkeypatch, handler, ai_context_turns=turns)
    assert asyncio.run(ai.generate_answer("new question", history)) == "정상 응답"


@pytest.mark.parametrize("status", [401, 429, 500, 302])
def test_upstream_http_failure(monkeypatch, caplog, status):
    def handler(request):
        return httpx.Response(status, json={"error": "private upstream details"},
                              headers={"Location": "https://other.test"})

    configure(monkeypatch, handler)
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("private question", [], user_id=42))
    assert (caught.value.status_code, caught.value.code) == (502, "AI_ERROR")
    assert "ai_call_failure user_id=42" in caplog.text
    assert f"upstream_status={status}" in caplog.text
    assert "private upstream details" not in caplog.text
    assert "private question" not in caplog.text
    assert "test-secret-not-a-real-key" not in caplog.text


@pytest.mark.parametrize("body", [{"choices": []}, {"choices": [{"message": {"content": "  "}}]},
                                  {"choices": [{"message": {"content": None}}]}])
def test_invalid_response(monkeypatch, body):
    configure(monkeypatch, lambda request: httpx.Response(200, json=body))
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("안녕", []))
    assert (caught.value.status_code, caught.value.code) == (502, "AI_ERROR")


def test_invalid_json(monkeypatch):
    configure(monkeypatch, lambda request: httpx.Response(200, text="not json"))
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("안녕", []))
    assert caught.value.code == "AI_ERROR"


@pytest.mark.parametrize("failure,code,status", [
    (httpx.ReadTimeout, "AI_TIMEOUT", 504),
    (httpx.ConnectError, "AI_ERROR", 502),
])
def test_transport_failures(monkeypatch, failure, code, status):
    def handler(request):
        raise failure("private exception details", request=request)

    configure(monkeypatch, handler)
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("안녕", []))
    assert (caught.value.status_code, caught.value.code) == (status, code)


def test_total_timeout(monkeypatch):
    async def handler(request):
        await asyncio.sleep(1)
        return success_response()

    configure(monkeypatch, handler, ai_timeout_seconds=0.01)
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("안녕", []))
    assert (caught.value.status_code, caught.value.code) == (504, "AI_TIMEOUT")


@pytest.mark.parametrize("overrides", [
    {"ai_api_key": ""}, {"ai_model": ""}, {"ai_base_url": ""},
    {"ai_base_url": "http://example.test/v1"},
    {"ai_base_url": "https://user:pass@example.test/v1"},
    {"ai_base_url": "https://example.test/v1?key=secret"},
    {"ai_timeout_seconds": 0}, {"ai_context_turns": -1},
])
def test_invalid_config_never_sends_request(monkeypatch, overrides):
    def handler(request):
        pytest.fail("invalid config must not send a request")

    configure(monkeypatch, handler, **overrides)
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("안녕", []))
    assert (caught.value.status_code, caught.value.code) == (502, "AI_ERROR")


@pytest.fixture
def chat_session_id():
    """라우트 테스트용 메모리 DB: 사용자 1명과 그 사용자의 세션 1개."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    with TestSession() as db:
        user = User(email="ai@example.com", password_hash="x")
        chat_session = ChatSession(user=user)
        db.add(chat_session)
        db.commit()
        current = CurrentUser(id=user.id, email=user.email)

    def override_get_db():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current
    yield chat_session.id
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)
    engine.dispose()


@pytest.mark.parametrize("upstream_status,expected_status,code", [
    (429, 502, "AI_ERROR"), (None, 504, "AI_TIMEOUT"),
])
def test_route_error_contract(
    monkeypatch, chat_session_id, upstream_status, expected_status, code, caplog
):
    def handler(request):
        if upstream_status is None:
            raise httpx.ReadTimeout("timeout", request=request)
        return httpx.Response(upstream_status)

    configure(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.post(
            f"/chat/sessions/{chat_session_id}/messages", json={"question": "안녕"}
        )
        assert response.status_code == expected_status
        assert response.json()["error"] == code
        assert response.json()["message"]
        assert "ai_call_failure user_id=1" in caplog.text
        assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("error", [FileNotFoundError("private path"), ValueError("private data")])
def test_glossary_failure_stops_provider_call(monkeypatch, caplog, error):
    configure(monkeypatch, lambda request: pytest.fail("invalid glossary must not call provider"))

    def broken_prompt(*args):
        raise error

    monkeypatch.setattr(ai, "get_system_prompt", broken_prompt)
    with pytest.raises(AppError) as caught:
        asyncio.run(ai.generate_answer("private question", [], user_id=42))
    assert (caught.value.status_code, caught.value.code) == (502, "AI_ERROR")
    assert "ai_call_failure user_id=42" in caplog.text
    assert "reason=glossary_unavailable" in caplog.text
    assert "private path" not in caplog.text
    assert "private data" not in caplog.text
    assert "private question" not in caplog.text


def test_followup_uses_only_enabled_context():
    history = [("JWT가 뭐야?", "토큰 설명")]
    question = "그럼 이걸 어떻게 써?"
    with_context = ai._build_messages(question, history, 1)
    without_context = ai._build_messages(question, history, 0)
    assert "놀이공원 손목띠" in with_context[0]["content"]
    assert "놀이공원 손목띠" not in without_context[0]["content"]
    assert len(without_context) == 2


def test_unregistered_term_uses_real_payload_contract_with_mock_provider(monkeypatch):
    def handler(request):
        messages = json.loads(request.content)["messages"]
        assert messages[0]["role"] == "system"
        assert "[]" in messages[0]["content"]
        assert "일반 지식으로 설명" in messages[0]["content"]
        assert messages[-1] == {"role": "user", "content": "Kubernetes가 뭐야?"}
        return httpx.Response(200, json={"choices": [{"message": {"content": "Mock Kubernetes answer"}}]})

    configure(monkeypatch, handler)
    assert asyncio.run(ai.generate_answer("Kubernetes가 뭐야?", [])) == "Mock Kubernetes answer"


@pytest.mark.parametrize("usage", [None, [], {"prompt_tokens": "private detail"},
                                  {"prompt_tokens": True}, {"prompt_tokens": 321, "completion_tokens": 99}])
def test_optional_usage_logging_does_not_break_response(monkeypatch, caplog, usage):
    import logging

    caplog.set_level(logging.INFO, logger="chatbot")
    body = success_response().json()
    body["usage"] = usage
    configure(monkeypatch, lambda request: httpx.Response(200, json=body))
    assert asyncio.run(ai.generate_answer("JWT가 뭐야?", [], user_id=42)) == "정상 응답"
    assert "system_prompt_chars=" in caplog.text
    assert "private detail" not in caplog.text
    if isinstance(usage, dict) and type(usage.get("prompt_tokens")) is int:
        assert "ai_provider_usage user_id=42" in caplog.text
        assert "prompt_tokens=321" in caplog.text
    else:
        assert "ai_provider_usage" not in caplog.text


UNTITLED_ANSWER = (
    "① 브랜치는 원본을 그대로 두고 따로 작업해 보는 갈림길이에요.\n"
    "② 식당에서 메인 요리를 먼저 서빙하고 새 메뉴는 분리된 주방에서 시험하는 것과 비슷해요.\n"
    "③ 미션에서는 여러 사람이 동시에 작업할 때 브랜치를 나눠 써요.\n"
    "④ 브랜치와 커밋은 달라요. 커밋은 기록이고 브랜치는 작업 줄기 이름이에요."
)


def test_untitled_provider_answer_gets_step_titles(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": UNTITLED_ANSWER}}]})

    configure(monkeypatch, handler)
    answer = asyncio.run(ai.generate_answer("브랜치는 왜 나눠?", []))
    assert answer.split("\n")[0::2] == ["① 한 줄 뜻", "② 일상 비유", "③ 미션에서 쓰이는 상황", "④ 헷갈리는 용어"]


def test_untitled_history_answer_is_sent_with_titles():
    messages = ai._build_messages("그럼 커밋은?", [("브랜치는 왜 나눠?", UNTITLED_ANSWER)], 5)
    assistant = [m["content"] for m in messages if m["role"] == "assistant"]
    assert assistant and assistant[0].startswith("① 한 줄 뜻\n브랜치는 원본을")
