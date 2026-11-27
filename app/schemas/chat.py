from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class SessionResponse(BaseModel):
    id: int
    title: str
    created_at: datetime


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
    id: int
    session_id: int
    question: str
    answer: str
    created_at: datetime
