import threading
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import auth, deps
from app.api.auth import hash_password, verify_password
from app.api.deps import ALGORITHM, create_access_token, decode_access_token
from app.core.config import Settings
from app.core.errors import AppError
from app.db.database import Base, get_db
from app.db.models import User
from app.main import app

SECRET = "test-only-secret-not-for-production-0123456789"


@pytest.fixture(autouse=True)
def jwt_settings(monkeypatch):
    settings = Settings(_env_file=None, jwt_secret=SECRET, jwt_expire_minutes=60)
    monkeypatch.setattr(deps, "get_settings", lambda: settings)


@pytest.fixture(autouse=True)
def reset_login_failures():
    auth._login_failures.clear()
    yield
    auth._login_failures.clear()


def _token(secret: str, exp_delta: timedelta, algorithm: str = ALGORITHM) -> str:
    payload = {"sub": "1", "email": "a@b.com", "exp": datetime.now(timezone.utc) + exp_delta}
    return jwt.encode(payload, secret, algorithm=algorithm)


def _assert_401(token: str) -> None:
    with pytest.raises(AppError) as caught:
        decode_access_token(token)
    assert (caught.value.status_code, caught.value.code) == (401, "UNAUTHORIZED")


def test_password_hash_roundtrip():
    hashed = hash_password("pw123456")
    assert hashed != "pw123456"
    assert verify_password("pw123456", hashed)
    assert not verify_password("wrong-pw", hashed)


def test_verify_rejects_over_72_bytes_without_crash():
    assert not verify_password("가" * 30, hash_password("pw123456"))  # 90바이트


def test_malformed_stored_hash_is_mismatch_and_logged(caplog):
    assert not verify_password("pw123456", "not-a-bcrypt-hash")
    assert "auth_hash_invalid" in caplog.text


@pytest.mark.parametrize("email", ["   a@b   ", "hello-world", "@example.com", "alice@"])
def test_signup_rejects_malformed_email(email):
    response = TestClient(app).post("/auth/signup", json={"email": email, "password": "pw123456"})
    assert response.status_code == 422


@pytest.mark.parametrize("password", [
    "abcdefgh",  # 숫자 없음
    "12345678",  # 영문 없음
    "비밀번호abc123",  # 한글
    "pw 123456",  # 공백
    "pw12345",  # 7자
    "a1" + "x" * 63,  # 65자
])
def test_signup_rejects_password_against_rule(password):
    response = TestClient(app).post("/auth/signup", json={"email": "a@b.com", "password": password})
    assert response.status_code == 422


@pytest.mark.parametrize("password", ["pw123456", "abc!@#123", "a1" + "x" * 62])
def test_signup_accepts_password_matching_rule(client, password):
    c, _ = client
    assert _signup(c, password=password).status_code == 201


def test_token_roundtrip():
    user = decode_access_token(create_access_token(7, "a@b.com"))
    assert (user.id, user.email) == (7, "a@b.com")


def test_garbage_token_rejected():
    _assert_401("not.a.jwt")


def test_wrong_secret_rejected():
    _assert_401(_token("attacker-secret-attacker-secret-attacker-secret", timedelta(minutes=5)))


def test_expired_token_rejected():
    _assert_401(_token(SECRET, timedelta(minutes=-1)))


@pytest.mark.parametrize("claims", [
    {"sub": "abc", "email": "a@b.com"},  # 숫자가 아닌 사용자 id
    {"sub": "1"},                         # email 없음
])
def test_signed_token_with_bad_claims_rejected(claims):
    exp = datetime.now(timezone.utc) + timedelta(minutes=5)
    _assert_401(jwt.encode({**claims, "exp": exp}, SECRET, algorithm=ALGORITHM))


def test_alg_none_token_rejected():
    _assert_401(jwt.encode({"sub": "1", "email": "a@b.com"}, None, algorithm="none"))


@pytest.mark.parametrize("weak_secret", ["", "secret", "x" * 31])
def test_weak_secret_refuses_to_sign(monkeypatch, weak_secret):
    monkeypatch.setattr(deps, "get_settings", lambda: Settings(_env_file=None, jwt_secret=weak_secret))
    with pytest.raises(RuntimeError):
        create_access_token(1, "a@b.com")


# ---- 회원가입·로그인 API (메모리 DB 사용, 실제 chatbot.db는 건드리지 않음) ----

@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app), TestSession
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def _signup(c, email="alice@example.com", password="pw123456"):
    return c.post("/auth/signup", json={"email": email, "password": password})


def test_signup_creates_user_with_hashed_password(client):
    c, TestSession = client
    response = _signup(c)
    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"
    with TestSession() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.com"))
    assert user.password_hash != "pw123456"
    assert verify_password("pw123456", user.password_hash)


def test_signup_duplicate_email_is_409_case_insensitive(client):
    c, _ = client
    _signup(c)
    response = _signup(c, email="  Alice@Example.COM ")
    assert response.status_code == 409
    assert response.json()["error"] == "DUPLICATE_EMAIL"


def test_login_returns_token_for_that_user(client):
    c, _ = client
    user_id = _signup(c).json()["id"]
    response = c.post("/auth/login", json={"email": "ALICE@example.com", "password": "pw123456"})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert decode_access_token(body["access_token"]).id == user_id


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    c, _ = client
    _signup(c)
    wrong_pw = c.post("/auth/login", json={"email": "alice@example.com", "password": "nope-nope"})
    no_user = c.post("/auth/login", json={"email": "bob@example.com", "password": "pw123456"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json()
    assert wrong_pw.json()["error"] == "INVALID_CREDENTIALS"


# ---- 로그인 시도 제한 (비밀번호 대입 방지) ----

def _login(c, email="alice@example.com", password="pw123456"):
    return c.post("/auth/login", json={"email": email, "password": password})


def _fail_logins(c, times, email="alice@example.com"):
    for _ in range(times):
        assert _login(c, email, "wrong-pass").status_code == 401


def test_login_locked_after_max_failures_even_with_right_password(client):
    c, _ = client
    _signup(c)
    _fail_logins(c, auth.MAX_LOGIN_FAILURES)
    response = _login(c)  # 맞는 비밀번호
    assert response.status_code == 429
    assert response.json()["error"] == "TOO_MANY_ATTEMPTS"


def test_unknown_email_is_locked_the_same_way(client):
    c, _ = client
    _signup(c)
    _fail_logins(c, auth.MAX_LOGIN_FAILURES)
    _fail_logins(c, auth.MAX_LOGIN_FAILURES, email="nobody@example.com")
    known = _login(c, password="wrong-pass")
    unknown = _login(c, "nobody@example.com", "wrong-pass")
    assert known.status_code == unknown.status_code == 429
    assert known.json() == unknown.json()


def test_lock_is_per_email_and_case_insensitive(client):
    c, _ = client
    _signup(c)
    _signup(c, email="bob@example.com")
    _fail_logins(c, auth.MAX_LOGIN_FAILURES, email="ALICE@example.com")
    assert _login(c).status_code == 429
    assert _login(c, "bob@example.com").status_code == 200


def test_success_resets_failure_count(client):
    c, _ = client
    _signup(c)
    _fail_logins(c, auth.MAX_LOGIN_FAILURES - 1)
    assert _login(c).status_code == 200
    _fail_logins(c, auth.MAX_LOGIN_FAILURES - 1)
    assert _login(c).status_code == 200


def test_lock_expires(client, monkeypatch):
    c, _ = client
    _signup(c)
    _fail_logins(c, auth.MAX_LOGIN_FAILURES)
    monkeypatch.setattr(auth, "LOGIN_LOCK_SECONDS", 0)  # 잠금 시간이 지난 것처럼
    assert _login(c).status_code == 200


def test_tracked_emails_are_pruned_when_full(monkeypatch):
    monkeypatch.setattr(auth, "MAX_TRACKED_EMAILS", 3)
    for i in range(3):
        auth._try_start_login(f"old{i}@example.com")
    monkeypatch.setattr(auth, "LOGIN_LOCK_SECONDS", 0)  # 기존 기록이 모두 만료된 것처럼
    auth._try_start_login("new@example.com")
    assert list(auth._login_failures) == ["new@example.com"]


def test_attempt_is_counted_before_password_check(client, monkeypatch):
    # bcrypt가 도는 동안에도 이미 1회로 세어져 있어야, 그 틈에 들어온 동시 요청이 공짜로 통과하지 못한다.
    c, _ = client
    seen = []

    def spy(password, password_hash):
        seen.append(auth._login_failures["alice@example.com"][0])
        return False

    monkeypatch.setattr(auth, "verify_password", spy)
    _login(c, password="wrong-pass")
    assert seen == [1]


def test_concurrent_attempts_cannot_exceed_limit():
    # 20개가 동시에 출발해도 확인+차감이 한 번에 일어나서 딱 MAX_LOGIN_FAILURES개만 통과한다.
    start = threading.Barrier(20)
    results = []

    def attempt():
        start.wait()
        results.append(auth._try_start_login("alice@example.com"))

    threads = [threading.Thread(target=attempt) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count(True) == auth.MAX_LOGIN_FAILURES


# ---- 채팅 API 보호: get_current_user (실제 토큰 검증, 바꿔 끼우지 않음) ----

@pytest.mark.parametrize("headers", [
    {},                                         # 헤더 없음
    {"Authorization": "Bearer not.a.jwt"},      # 엉터리 토큰
    {"Authorization": "Basic YWxpY2U6cHc="},    # Bearer가 아닌 형식
])
def test_chat_api_requires_valid_token(client, headers):
    c, _ = client
    response = c.get("/chat/sessions", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"] == "UNAUTHORIZED"


def test_chat_api_works_with_login_token(client):
    c, _ = client
    _signup(c)
    token = c.post("/auth/login", json={"email": "alice@example.com", "password": "pw123456"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = c.post("/chat/sessions", headers=headers)
    assert created.status_code == 201
    listed = c.get("/chat/sessions", headers=headers)
    assert [s["id"] for s in listed.json()] == [created.json()["id"]]
