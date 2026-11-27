from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경 변수(.env)를 한곳에서 읽는다. 키 목록은 .env.example 참고."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    database_url: str = "sqlite:///./chatbot.db"

    jwt_secret: str = ""
    jwt_expire_minutes: int = 60

    ai_api_key: str = ""
    ai_base_url: str = ""
    ai_model: str = ""
    ai_timeout_seconds: float = 30
    ai_context_turns: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()
