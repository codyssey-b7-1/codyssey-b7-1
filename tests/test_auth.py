from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.api.auth import hash_password, verify_password
from app.api.deps import ALGORITHM, create_access_token, decode_access_token
from app.core.config import Settings
from app.core.errors import AppError
from app.main import app

SECRET = "test-only-secret-not-for-production-0123456789"


@pytest.fixture(autouse=True)
def jwt_settings(monkeypatch):
    settings = Settings(_env_file=None, jwt_secret=SECRET, jwt_expire_minutes=60)
    monkeypatch.setattr(deps, "get_settings", lambda: settings)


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


def test_signup_rejects_password_over_72_bytes():
    response = TestClient(app).post("/auth/signup", json={"email": "a@b.com", "password": "가" * 30})
    assert response.status_code == 422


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
