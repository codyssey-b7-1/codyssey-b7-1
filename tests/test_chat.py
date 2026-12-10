"""채팅 API 테스트 (메모리 DB 사용, 실제 chatbot.db는 건드리지 않음).

로그인 방식과 상관없이 돌도록 get_current_user를 테스트 사용자로 바꿔 끼운다.
"""

import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import chat
from app.api.deps import CurrentUser, get_current_user
from app.core.config import Settings
from app.core.errors import AppError
from app.db.database import Base, enable_sqlite_foreign_keys, get_db
from app.db.models import ChatSession, Message, User
from app.main import app

ALICE = CurrentUser(id=1, email="alice@example.com")
BOB = CurrentUser(id=2, email="bob@example.com")


@pytest.fixture
def env(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with TestSession() as db:
        db.add_all([User(id=u.id, email=u.email, password_hash="x") for u in (ALICE, BOB)])
        db.commit()

    state = {"user": ALICE, "histories": [], "ai_user_ids": [], "answer": "테스트 응답"}

    def override_get_db():
        with TestSession() as session:
            yield session

    async def fake_answer(
        question: str, history: list[tuple[str, str]], *, user_id: int | None = None
    ) -> str:
        state["histories"].append(history)
        state["ai_user_ids"].append(user_id)
        if isinstance(state["answer"], Exception):
            raise state["answer"]
        return state["answer"]

    settings = Settings(_env_file=None, ai_context_turns=2)
    monkeypatch.setattr(chat, "get_settings", lambda: settings)
    monkeypatch.setattr(chat, "generate_answer", fake_answer)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: state["user"]
    yield TestClient(app), TestSession, state
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)
    engine.dispose()


def _new_session(client) -> int:
    response = client.post("/chat/sessions")
    assert response.status_code == 201
    return response.json()["id"]


def _ask(client, session_id, question="CPU가 뭐야?"):
    return client.post(f"/chat/sessions/{session_id}/messages", json={"question": question})


def test_create_session_saves_to_db(env):
    client, TestSession, _ = env
    body = client.post("/chat/sessions").json()
    assert body["title"] == "새 대화"
    assert body["created_at"].endswith("Z")
    with TestSession() as db:
        saved = db.get(ChatSession, body["id"])
        assert saved.user_id == ALICE.id


def test_create_session_for_user_not_in_db_is_401(env, caplog):
    client, TestSession, state = env
    state["user"] = CurrentUser(id=99, email="ghost@example.com")
    response = client.post("/chat/sessions")
    assert response.status_code == 401
    assert response.json()["error"] == "UNAUTHORIZED"
    assert "session_user_missing user_id=99" in caplog.text
    with TestSession() as db:
        assert db.scalars(select(ChatSession)).all() == []


def test_list_sessions_only_mine_newest_first(env):
    client, _, state = env
    first, second = _new_session(client), _new_session(client)
    state["user"] = BOB
    _new_session(client)
    state["user"] = ALICE
    assert [s["id"] for s in client.get("/chat/sessions").json()] == [second, first]


def test_delete_session_hides_it_but_keeps_log(env):
    client, TestSession, state = env
    session_id = _new_session(client)
    _ask(client, session_id, "삭제할 질문")
    other = _new_session(client)

    assert client.delete(f"/chat/sessions/{session_id}").status_code == 204
    assert [s["id"] for s in client.get("/chat/sessions").json()] == [other]
    assert client.get(f"/chat/sessions/{session_id}/messages").status_code == 404
    assert _ask(client, session_id).status_code == 404
    assert client.delete(f"/chat/sessions/{session_id}").status_code == 404
    with TestSession() as db:  # 지워도 DB에는 질문·답변 로그가 남는다
        assert db.get(ChatSession, session_id).deleted_at is not None
        assert db.query(Message).filter_by(session_id=session_id).count() == 1


def test_cannot_delete_other_users_session(env):
    client, TestSession, state = env
    session_id = _new_session(client)
    state["user"] = BOB
    assert client.delete(f"/chat/sessions/{session_id}").status_code == 404
    state["user"] = ALICE
    assert [s["id"] for s in client.get("/chat/sessions").json()] == [session_id]


def test_question_length_limit_is_500(env):
    client, _, _ = env
    session_id = _new_session(client)
    assert _ask(client, session_id, "가" * 500).status_code == 201
    too_long = _ask(client, session_id, "가" * 501)
    assert too_long.status_code == 422
    assert too_long.json()["error"] == "INVALID_INPUT"


def test_send_message_saves_question_and_answer(env):
    client, TestSession, state = env
    session_id = _new_session(client)
    response = _ask(client, session_id, "  RAM이 뭐야?  ")
    assert response.status_code == 201
    assert state["ai_user_ids"] == [ALICE.id]
    body = response.json()
    assert (body["session_id"], body["question"], body["answer"]) == (
        session_id, "RAM이 뭐야?", "테스트 응답"
    )
    with TestSession() as db:
        saved = db.get(Message, body["id"])
        assert (saved.question, saved.answer) == ("RAM이 뭐야?", "테스트 응답")


def test_list_messages_in_order_and_times_in_utc(env):
    client, _, _ = env
    session_id = _new_session(client)
    for question in ["첫 질문", "둘째 질문"]:
        _ask(client, session_id, question)
    messages = client.get(f"/chat/sessions/{session_id}/messages").json()
    assert [m["question"] for m in messages] == ["첫 질문", "둘째 질문"]
    assert all(m["created_at"].endswith("Z") for m in messages)


def test_recent_history_sent_to_ai_oldest_first_and_limited(env):
    client, _, state = env
    session_id = _new_session(client)
    for question in ["q1", "q2", "q3", "q4"]:
        _ask(client, session_id, question)
    assert state["histories"][0] == []
    # AI_CONTEXT_TURNS=2 이므로 직전 두 턴만, 오래된 것부터
    assert state["histories"][-1] == [("q2", "테스트 응답"), ("q3", "테스트 응답")]


def test_history_not_mixed_between_sessions(env):
    client, _, state = env
    first, second = _new_session(client), _new_session(client)
    _ask(client, first, "다른 대화")
    _ask(client, second, "새 질문")
    assert state["histories"][-1] == []


def test_first_question_becomes_title(env):
    client, _, _ = env
    session_id = _new_session(client)
    _ask(client, session_id, "가" * 30)
    _ask(client, session_id, "두 번째 질문은 제목을 바꾸지 않음")
    title = client.get("/chat/sessions").json()[0]["title"]
    assert title == "가" * 24 + "…"


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/chat/sessions/{id}/messages"),
        ("post", "/chat/sessions/{id}/messages"),
    ],
)
def test_other_users_session_is_404(env, method, path):
    client, _, state = env
    alice_session = _new_session(client)
    state["user"] = BOB
    response = client.request(method, path.format(id=alice_session), json={"question": "몰래"})
    assert response.status_code == 404
    assert response.json()["error"] == "NOT_FOUND"
    assert state["histories"] == []  # 남의 세션이면 AI를 부르지 않는다


def test_missing_session_is_404(env):
    client, _, _ = env
    assert client.get("/chat/sessions/999/messages").status_code == 404
    assert _ask(client, 999).status_code == 404


def test_ai_failure_saves_nothing(env):
    client, TestSession, state = env
    session_id = _new_session(client)
    state["answer"] = AppError(502, "AI_ERROR", "AI 응답을 받지 못했습니다.")
    response = _ask(client, session_id)
    assert response.status_code == 502
    with TestSession() as db:
        assert db.scalars(select(Message)).all() == []
        assert db.get(ChatSession, session_id).title == "새 대화"


def test_save_success_logged(env, caplog):
    caplog.set_level(logging.INFO, logger="chatbot")
    client, _, _ = env
    session_id = _new_session(client)
    _ask(client, session_id)
    assert f"session_save_success user_id=1 session_id={session_id}" in caplog.text
    assert f"message_save_success user_id=1 session_id={session_id}" in caplog.text


def test_save_failure_rolls_back_and_logged(env, monkeypatch, caplog):
    client, TestSession, _ = env
    session_id = _new_session(client)

    def broken_commit(self):
        raise OperationalError("COMMIT", {}, Exception("disk full"))

    monkeypatch.setattr(Session, "commit", broken_commit)
    response = _ask(client, session_id, "비밀 질문 내용")
    assert response.status_code == 500
    assert response.json()["error"] == "DB_ERROR"
    assert "message_save_failure user_id=1 session_id=" in caplog.text
    assert "reason=OperationalError" in caplog.text
    assert "비밀 질문 내용" not in caplog.text  # 질문 내용은 로그에 남기지 않는다
    monkeypatch.undo()
    with TestSession() as db:
        assert db.scalars(select(Message)).all() == []
        assert db.get(ChatSession, session_id).title == "새 대화"


def test_blank_question_rejected(env):
    client, _, _ = env
    response = _ask(client, _new_session(client), "   ")
    assert response.status_code == 422
    assert response.json()["error"] == "INVALID_INPUT"
