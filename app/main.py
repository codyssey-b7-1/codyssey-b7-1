from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat
from app.core.errors import register_error_handlers
from app.core.logging import logger, setup_logging
from app.db import models  # noqa: F401  (테이블 등록)
from app.db.database import Base, engine

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


setup_logging()
app = FastAPI(title="codyssey-b7-1 chatbot", lifespan=lifespan)
register_error_handlers(app)
app.include_router(auth.router)
app.include_router(chat.router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def log_request(request: Request, call_next):
    logger.info("request_received method=%s path=%s", request.method, request.url.path)
    return await call_next(request)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
