import threading
import time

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

# 비밀번호 대입 공격 방지: 같은 이메일로 LOGIN_LOCK_SECONDS 안에 MAX_LOGIN_FAILURES번 틀리면 잠근다.
# 없는 이메일도 똑같이 세어서, 잠김 여부로 가입 여부를 알 수 없게 한다.
# ponytail: 서버 메모리에 저장해 재시작하면 초기화되고 서버가 여러 대면 따로 센다. 그때는 Redis 등 공용 저장소로 옮긴다.
MAX_LOGIN_FAILURES = 5
LOGIN_LOCK_SECONDS = 300
MAX_TRACKED_EMAILS = 10_000  # 아무 이메일이나 계속 보내 메모리를 채우는 공격 대비
_login_failures: dict[str, tuple[int, float]] = {}  # 이메일 -> (실패 횟수, 첫 실패 시각)
_failures_lock = threading.Lock()  # 로그인 요청이 여러 스레드에서 동시에 처리되므로


def _expired(first_failed_at: float, now: float) -> bool:
    return now - first_failed_at >= LOGIN_LOCK_SECONDS


def _is_locked(email: str) -> bool:
    with _failures_lock:
        count, first_failed_at = _login_failures.get(email, (0, 0.0))
        if _expired(first_failed_at, time.monotonic()):
            _login_failures.pop(email, None)
            return False
        return count >= MAX_LOGIN_FAILURES


def _record_failure(email: str) -> None:
    with _failures_lock:
        now = time.monotonic()
        if len(_login_failures) >= MAX_TRACKED_EMAILS:
            for key in [k for k, (_, t) in _login_failures.items() if _expired(t, now)]:
                del _login_failures[key]
        count, first_failed_at = _login_failures.get(email, (0, now))
        if _expired(first_failed_at, now):
            count, first_failed_at = 0, now
        _login_failures[email] = (count + 1, first_failed_at)


def _clear_failures(email: str) -> None:
    with _failures_lock:
        _login_failures.pop(email, None)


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
    # 잠긴 동안에는 비밀번호를 확인하지 않는다. 맞는 비밀번호여도 거절해야 대입을 계속할 수 없다.
    if _is_locked(body.email):
        logger.warning("login_blocked reason=too_many_failures")
        raise AppError(
            429, "TOO_MANY_ATTEMPTS", "로그인 시도가 너무 많습니다. 5분 후 다시 시도해 주세요."
        )

    user = db.scalar(select(User).where(User.email == body.email))
    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        # 이메일이 없는지 비밀번호가 틀렸는지 구분하지 않는다 (가입 여부 노출 방지).
        _record_failure(body.email)
        logger.warning("login_fail reason=invalid_credentials")
        raise AppError(401, "INVALID_CREDENTIALS", "이메일 또는 비밀번호가 올바르지 않습니다.")

    _clear_failures(body.email)
    logger.info("login_success user_id=%s", user.id)
    return TokenResponse(access_token=create_access_token(user.id, user.email))
