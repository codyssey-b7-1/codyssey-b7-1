from fastapi.testclient import TestClient

from app.api import chat
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_index_and_static():
    assert client.get("/").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_message_returns_answer(monkeypatch):
    async def fake_answer(question: str, history: list[tuple[str, str]]) -> str:
        return "테스트 응답"

    monkeypatch.setattr(chat, "generate_answer", fake_answer)
    response = client.post("/chat/sessions/1/messages", json={"question": "안녕"})
    assert response.status_code == 201
    assert response.json()["question"] == "안녕"
    assert response.json()["answer"] == "테스트 응답"


def test_blank_question_rejected():
    response = client.post("/chat/sessions/1/messages", json={"question": "   "})
    assert response.status_code == 422
    assert response.json()["error"] == "INVALID_INPUT"
