import time
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat
from app.api.deps import MIN_SECRET_BYTES
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import logger, setup_logging
from app.db import models  # noqa: F401  (테이블 등록)
from app.db.database import Base, engine, ensure_session_deleted_at

STATIC_DIR = Path(__file__).parent / "static"


def warn_on_missing_config() -> None:
    """서버를 켤 때 빠진 설정을 로그로 알린다. 값은 기록하지 않고 키 이름만 남긴다."""
    settings = get_settings()
    if len(settings.jwt_secret.encode()) < MIN_SECRET_BYTES:
        logger.warning("config_warning key=JWT_SECRET problem=missing_or_too_short effect=login_fails")
    for key, value in (
        ("AI_API_KEY", settings.ai_api_key),
        ("AI_BASE_URL", settings.ai_base_url),
        ("AI_MODEL", settings.ai_model),
    ):
        if not value.strip():
            logger.warning("config_warning key=%s problem=empty effect=chat_returns_AI_ERROR", key)


@asynccontextmanager
async def lifespan(app: FastAPI):
    warn_on_missing_config()
    Base.metadata.create_all(bind=engine)
    ensure_session_deleted_at(engine)
    yield


setup_logging()
app = FastAPI(title="codyssey-b7-1 chatbot", lifespan=lifespan)
register_error_handlers(app)
app.include_router(auth.router)
app.include_router(chat.router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def log_request(request: Request, call_next):
    # 같은 요청의 시작·종료 로그를 request_id로 이어서 볼 수 있다. 쿼리 문자열은 기록하지 않는다.
    request_id = uuid4().hex[:8]
    method, path = request.method, request.url.path
    logger.info("request_received request_id=%s method=%s path=%s", request_id, method, path)
    started = time.perf_counter()
    status = 500  # 처리 중 예외가 나면 오류 응답(500)으로 나가므로 기본값을 500으로 둔다.
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        latency_ms = int((time.perf_counter() - started) * 1000)
        logger.info(
            "request_completed request_id=%s method=%s path=%s status=%s latency_ms=%s",
            request_id, method, path, status, latency_ms,
        )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
