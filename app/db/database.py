from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

database_url = get_settings().database_url
connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}

engine = create_engine(database_url, connect_args=connect_args)


def enable_sqlite_foreign_keys(target_engine: Engine) -> None:
    """SQLite는 기본적으로 외래 키를 검사하지 않으므로 연결마다 켠다."""
    if target_engine.dialect.name != "sqlite":
        return

    @event.listens_for(target_engine, "connect")
    def _set_pragma(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


enable_sqlite_foreign_keys(engine)
SessionLocal =sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def ensure_session_deleted_at(target_engine: Engine) -> None:
    """예전에 만든 DB 파일에는 chat_sessions.deleted_at이 없어서 한 번만 추가한다."""
    inspector = inspect(target_engine)
    if "chat_sessions" not in inspector.get_table_names():
        return
    if any(column["name"] == "deleted_at" for column in inspector.get_columns("chat_sessions")):
        return
    with target_engine.begin() as connection:
        connection.execute(text("ALTER TABLE chat_sessions ADD COLUMN deleted_at DATETIME"))
