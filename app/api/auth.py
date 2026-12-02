import bcrypt
from fastapi import APIRouter

from app.core.errors import AppError
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:  # 72바이트 초과 등 bcrypt가 거부하는 입력은 불일치로 처리
        return False


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(body: SignupRequest):
    # TODO(A): 중복 확인, 비밀번호 해시(bcrypt), 저장
    raise AppError(501, "NOT_IMPLEMENTED", "회원가입은 아직 구현 전입니다.")


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    # TODO(A): 비밀번호 검증 후 JWT 발급
    raise AppError(501, "NOT_IMPLEMENTED", "로그인은 아직 구현 전입니다.")
