import logging

from app import main
from app.core.config import Settings


def _warnings(monkeypatch, caplog, **values) -> str:
    monkeypatch.setattr(main, "get_settings", lambda: Settings(_env_file=None, **values))
    with caplog.at_level(logging.WARNING, logger="chatbot"):
        main.warn_on_missing_config()
    return caplog.text


def test_warns_for_every_missing_key(monkeypatch, caplog):
    text = _warnings(monkeypatch, caplog)
    for key in ("JWT_SECRET", "AI_API_KEY", "AI_BASE_URL", "AI_MODEL"):
        assert f"key={key}" in text


def test_short_jwt_secret_is_warned_and_value_not_logged(monkeypatch, caplog):
    text = _warnings(monkeypatch, caplog, jwt_secret="short-secret-value")
    assert "key=JWT_SECRET" in text
    assert "short-secret-value" not in text


def test_no_warning_when_configured(monkeypatch, caplog):
    text = _warnings(
        monkeypatch, caplog,
        jwt_secret="x" * 32, ai_api_key="k-test", ai_base_url="https://example.com/v1", ai_model="m",
    )
    assert "config_warning" not in text
    assert "k-test" not in text
