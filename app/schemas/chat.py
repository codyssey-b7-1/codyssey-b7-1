from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _as_utc(value: datetime) -> datetime:
    # SQLite는 시간대를 저장하지 않아 다시 읽으면 naive 값이 된다. 저장은 항상 UTC이므로 UTC로 표시한다.
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime

    _utc_created_at = field_validator("created_at")(_as_utc)


class MessageRequest(BaseModel):
    question: str = Field(max_length=2000)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("question must not be blank")
        return stripped


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    question: str
    answer: str
    created_at: datetime

    _utc_created_at = field_validator("created_at")(_as_utc)
