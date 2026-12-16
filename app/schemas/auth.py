import re

from pydantic import BaseModel, Field, field_validator

BCRYPT_MAX_BYTES = 72  # bcrypt가 받는 비밀번호 최대 길이(바이트)
# 영문 1개 이상 + 숫자 1개 이상, 공백을 뺀 ASCII 문자(!부터 ~까지)만 허용
PASSWORD_PATTERN = re.compile(r"(?=.*[A-Za-z])(?=.*[0-9])[!-~]+")


def normalize_email(value: str) -> str:
    # Alice@x.com 과 alice@x.com 이 서로 다른 계정이 되지 않도록 통일한다.
    return value.strip().lower()


class SignupRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=64)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        # 공백을 지운 "뒤에" 검사해야 '   a@b   ' 같은 입력이 최소 길이를 우회하지 못한다.
        value = normalize_email(value)
        local, at, domain = value.partition("@")
        if len(value) < 5 or not (local and at and domain):
            raise ValueError("invalid email")
        return value

    @field_validator("password")
    @classmethod
    def valid_password(cls, value: str) -> str:
        # ASCII는 글자당 1바이트라 64자 제한만으로 bcrypt의 72바이트를 넘지 않는다.
        if not PASSWORD_PATTERN.fullmatch(value):
            raise ValueError("invalid password")
        return value


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=64)

    _normalize_email = field_validator("email")(normalize_email)


class UserResponse(BaseModel):
    id: int
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
