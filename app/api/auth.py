import bcrypt
from fastapi import APIRouter

from app.core.errors import AppError
from app.core.logging import logger
from app.schemas.auth import (
    BCRYPT_MAX_BYTES,
    LoginRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode()
    if len(raw) > BCRYPT_MAX_BYTES:  # bcrypt가 받지 않는 길이는 가입될 수 없으므로 불일치
        return False
    try:
        return bcrypt.checkpw(raw, password_hash.encode())
    except ValueError:
        # 저장된 해시 형식이 깨진 경우. 비밀번호 틀림과 구분되도록 기록만 남긴다.
        logger.error("auth_hash_invalid")
        return False


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(body: SignupRequest):
    # TODO(A): 중복 확인, 비밀번호 해시(bcrypt), 저장
    raise AppError(501, "NOT_IMPLEMENTED", "회원가입은 아직 구현 전입니다.")


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    # TODO(A): 비밀번호 검증 후 JWT 발급
    raise AppError(501, "NOT_IMPLEMENTED", "로그인은 아직 구현 전입니다.")
