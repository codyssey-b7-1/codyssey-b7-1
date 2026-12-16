"""Real auth/router/DB, mocked external AI transport; no API key or network needed."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import chat, deps
from app.core.config import Settings
from app.db.database import Base, enable_sqlite_foreign_keys, get_db
from app import main
from app.main import app
from app.services import ai
from app.services.terms import get_system_prompt


@pytest.fixture
def integrated_chat(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)
    settings = Settings(
        _env_file=None, jwt_secret="test-only-secret-" * 4,
        ai_api_key="test-only-provider-key", ai_base_url="https://example.test/v1",
        ai_model="test-model", ai_timeout_seconds=2, ai_context_turns=2,
    )
    for module in (ai, chat, deps):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    state = {"calls": [], "fail": False}

    def handler(request):
        payload = json.loads(request.content)
        state["calls"].append(payload)
        assert "user_id" not in payload
        if state["fail"]:
            return httpx.Response(429, json={"error": "private provider detail"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "검증용 응답"}}]})

    def override_db():
        with test_session() as db:
            yield db

    monkeypatch.setattr(ai, "_make_client", lambda timeout: httpx.AsyncClient(
        transport=httpx.MockTransport(handler), timeout=timeout, follow_redirects=False
    ))
    monkeypatch.setitem(app.dependency_overrides, get_db, override_db)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    # Do not override JWT authentication or the actual AI service.
    with TestClient(app) as client:
        yield client, state
    engine.dispose()


def register_and_login(client, email):
    credentials = {"email": email, "password": "test-only-password1"}
    signup = client.post("/auth/signup", json=credentials)
    assert signup.status_code == 201
    login = client.post("/auth/login", json=credentials)
    assert login.status_code == 200
    return signup.json()["id"], {"Authorization": "Bearer " + login.json()["access_token"]}


def new_session(client, headers):
    response = client.post("/chat/sessions", headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def ask(client, headers, session_id, question):
    return client.post(f"/chat/sessions/{session_id}/messages", headers=headers,
                       json={"question": question})


def test_login_prompt_context_and_saved_messages(integrated_chat):
    client, state = integrated_chat
    assert client.post("/chat/sessions").status_code == 401
    _, headers = register_and_login(client, "first@example.test")
    session_id = new_session(client, headers)
    assert ask(client, headers, session_id, "JWT가 뭐야?").status_code == 201
    assert ask(client, headers, session_id, "그럼 여기서는 어떻게 써?").status_code == 201
    assert state["calls"][0]["messages"] == [
        {"role": "system", "content": get_system_prompt("JWT가 뭐야?")},
        {"role": "user", "content": "JWT가 뭐야?"},
    ]
    assert state["calls"][1]["messages"] == [
        {"role": "system", "content": get_system_prompt(
            "그럼 여기서는 어떻게 써?", [("JWT가 뭐야?", "검증용 응답")]
        )},
        {"role": "user", "content": "JWT가 뭐야?"},
        {"role": "assistant", "content": "검증용 응답"},
        {"role": "user", "content": "그럼 여기서는 어떻게 써?"},
    ]
    history = client.get(f"/chat/sessions/{session_id}/messages", headers=headers)
    assert history.status_code == 200
    assert [(row["question"], row["answer"]) for row in history.json()] == [
        ("JWT가 뭐야?", "검증용 응답"), ("그럼 여기서는 어떻게 써?", "검증용 응답")
    ]
    new_id = new_session(client, headers)
    assert ask(client, headers, new_id, "SQLite가 뭐야?").status_code == 201
    assert len(state["calls"][-1]["messages"]) == 2
    assert "놀이공원 손목띠" not in state["calls"][-1]["messages"][0]["content"]
    assert "SQLite" in state["calls"][-1]["messages"][0]["content"]
    _, other = register_and_login(client, "other@example.test")
    before = len(state["calls"])
    assert ask(client, other, session_id, "다른 사람의 세션").status_code == 404
    assert len(state["calls"]) == before


def test_authenticated_failure_log_and_no_db_save(integrated_chat, caplog):
    client, state = integrated_chat
    # Create two users so that hard-coded user_id=1 cannot satisfy this test.
    register_and_login(client, "first@example.test")
    user_id, headers = register_and_login(client, "second@example.test")
    session_id = new_session(client, headers)
    state["fail"] = True
    response = ask(client, headers, session_id, "private-question")
    assert response.status_code == 502
    assert response.json()["error"] == "AI_ERROR"
    assert f"ai_call_failure user_id={user_id}" in caplog.text
    assert "upstream_status=429" in caplog.text
    for secret in ("private-question", "private provider detail", "test-only-provider-key",
                   headers["Authorization"]):
        assert secret not in caplog.text
    history = client.get(f"/chat/sessions/{session_id}/messages", headers=headers)
    assert history.status_code == 200
    assert history.json() == []
    assert client.get("/health").status_code == 200
