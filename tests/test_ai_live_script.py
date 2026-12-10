"""Test the opt-in CLI without using a provider or consuming API quota."""

import asyncio

import pytest

from app.core.errors import AppError
from scripts import check_ai_live


@pytest.mark.parametrize("case,expected_count", [("unregistered", 1), ("registered", 1),
                                                 ("comparison", 1), ("followup", 2), ("all", 4)])
def test_selected_live_cases(case, expected_count, monkeypatch, capsys):
    calls = []

    async def fake_answer(question, history):
        calls.append((question, list(history)))
        return "테스트 응답"

    monkeypatch.setattr(check_ai_live, "generate_answer", fake_answer)
    assert asyncio.run(check_ai_live.main(case)) == 0
    assert len(calls) == expected_count
    assert f"PASS: {expected_count}" in capsys.readouterr().out
    if case == "unregistered":
        assert calls == [("Kubernetes가 뭐야?", [])]
    if case == "followup":
        assert calls[1][1] == [("JWT가 뭐야?", "테스트 응답")]


def test_live_failure_is_not_retried(monkeypatch, capsys):
    calls = []

    async def fake_answer(question, history):
        calls.append(question)
        raise AppError(502, "AI_ERROR", "private detail")

    monkeypatch.setattr(check_ai_live, "generate_answer", fake_answer)
    assert asyncio.run(check_ai_live.main("unregistered")) == 1
    assert calls == ["Kubernetes가 뭐야?"]
    output = capsys.readouterr().out
    assert "FAIL: 502 AI_ERROR" in output
    assert "private detail" not in output


@pytest.mark.parametrize("value", ["-1", "nan", "inf"])
def test_cli_rejects_invalid_delay(value):
    with pytest.raises(SystemExit):
        check_ai_live.parse_args(["--delay", value])
