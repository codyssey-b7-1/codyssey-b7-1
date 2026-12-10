import logging

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _messages(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "chatbot"]


def test_request_logs_start_and_end_with_status_and_latency(caplog):
    with caplog.at_level(logging.INFO, logger="chatbot"):
        client.get("/health")
    start = next(m for m in _messages(caplog) if m.startswith("request_received"))
    end = next(m for m in _messages(caplog) if m.startswith("request_completed"))
    assert "method=GET path=/health" in start
    assert "status=200" in end and "latency_ms=" in end
    # 시작·종료 로그는 같은 request_id로 이어진다.
    assert start.split("request_id=")[1].split()[0] == end.split("request_id=")[1].split()[0]


def test_error_status_is_logged(caplog):
    with caplog.at_level(logging.INFO, logger="chatbot"):
        client.get("/no-such-path")
    assert any("status=404" in m for m in _messages(caplog) if m.startswith("request_completed"))


def test_query_string_is_not_logged(caplog):
    with caplog.at_level(logging.INFO, logger="chatbot"):
        client.get("/health?token=secret-value")
    assert "secret-value" not in caplog.text
