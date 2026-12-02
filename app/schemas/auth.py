from pydantic import BaseModel, Field, field_validator

BCRYPT_MAX_BYTES = 72  # bcrypt가 받는 비밀번호 최대 길이(바이트)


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
