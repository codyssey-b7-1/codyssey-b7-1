from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import logger

ALGORITHM = "HS256"
MIN_SECRET_BYTES = 32  # HS256 권장 최소 길이 (RFC 7518)
bearer_scheme = HTTPBearer(auto_error=False)  # 헤더가 없을 때 403 대신 우리 형식의 401을 주기 위해


@dataclass
class CurrentUser:
    id: int
    email: str


def _jwt_secret() -> str:
    secret = get_settings().jwt_secret
    # 비어 있거나 짧은 키는 대입 공격으로 맞혀 토큰을 위조할 수 있으므로 서버 설정 오류로 막는다.
    if len(secret.encode()) < MIN_SECRET_BYTES:
        raise RuntimeError(
            f"JWT_SECRET이 없거나 {MIN_SECRET_BYTES}바이트보다 짧습니다. .env.example의 생성 명령을 사용하세요."
        )
    return secret


def create_access_token(user_id: int, email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=get_settings().jwt_expire_minutes)
    payload = {"sub": str(user_id), "email": email, "exp": expire}
    return jwt.encode(payload, _jwt_secret(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> CurrentUser:
    """토큰을 검증해 사용자 정보를 돌려준다. 잘못됐거나 만료되면 401."""
    secret = _jwt_secret()
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[ALGORITHM],  # 알고리즘 고정: alg=none 등 바꿔치기 차단
            options={"require": ["exp", "sub"]},
        )
        return CurrentUser(id=int(payload["sub"]), email=payload["email"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        logger.warning("auth_token_invalid reason=%s", type(exc).__name__)
        raise AppError(401, "UNAUTHORIZED", "로그인이 만료되었거나 올바르지 않습니다.") from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """Authorization: Bearer <토큰>을 검증해 로그인한 사용자를 돌려준다. 없거나 잘못되면 401."""
    if credentials is None:  # 헤더가 없거나 Bearer 형식이 아님
        raise AppError(401, "UNAUTHORIZED", "로그인이 필요합니다.")
    return decode_access_token(credentials.credentials)
