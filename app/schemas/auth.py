from pydantic import BaseModel, Field, field_validator

BCRYPT_MAX_BYTES = 72  # bcrypt가 받는 비밀번호 최대 길이(바이트)


def normalize_email(value: str) -> str:
    # Alice@x.com 과 alice@x.com 이 서로 다른 계정이 되지 않도록 통일한다.
    return value.strip().lower()


class SignupRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=64)

    _normalize_email = field_validator("email")(normalize_email)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        # 64는 글자 수 제한이다. 한글은 글자당 3바이트라 64자 안이어도 72바이트를 넘을 수 있다.
        if len(value.encode()) > BCRYPT_MAX_BYTES:
            raise ValueError("password too long in bytes")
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
