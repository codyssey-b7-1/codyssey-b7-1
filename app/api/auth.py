import bcrypt
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import create_access_token
from app.core.errors import AppError
from app.core.logging import logger
from app.db.database import get_db
from app.db.models import User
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


# 없는 이메일로 로그인할 때도 bcrypt 비교를 한 번 해서, 응답 시간으로 가입 여부를 알 수 없게 한다.
_DUMMY_HASH = hash_password("dummy-password-for-timing")


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(body: SignupRequest, db: Session = Depends(get_db)) -> UserResponse:
    if db.scalar(select(User).where(User.email == body.email)) is not None:
        raise AppError(409, "DUPLICATE_EMAIL", "이미 가입된 이메일입니다.")

    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # 동시에 같은 이메일로 가입한 경우 (email unique 제약)
        db.rollback()
        raise AppError(409, "DUPLICATE_EMAIL", "이미 가입된 이메일입니다.") from None

    logger.info("signup_success user_id=%s", user.id)
    return UserResponse(id=user.id, email=user.email)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == body.email))
    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        # 이메일이 없는지 비밀번호가 틀렸는지 구분하지 않는다 (가입 여부 노출 방지).
        logger.warning("login_fail reason=invalid_credentials")
        raise AppError(401, "INVALID_CREDENTIALS", "이메일 또는 비밀번호가 올바르지 않습니다.")

    logger.info("login_success user_id=%s", user.id)
    return TokenResponse(access_token=create_access_token(user.id, user.email))
