from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.database import Base, enable_sqlite_foreign_keys
from app.db.models import DEFAULT_SESSION_TITLE, ChatSession, Message, User


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def make_user(db: Session, email: str = "user@example.com") -> User:
    user = User(email=email, password_hash="hashed")
    db.add(user)
    db.commit()
    return user


def test_tables_and_columns(db: Session):
    inspector = inspect(db.get_bind())
    columns = {
        table: {column["name"] for column in inspector.get_columns(table)}
        for table in inspector.get_table_names()
    }
    assert columns == {
        "users": {"id", "email", "password_hash", "created_at"},
        "chat_sessions": {"id", "user_id", "title", "created_at", "deleted_at"},
        "messages": {"id", "session_id", "question", "answer", "created_at"},
    }


def test_user_session_message_are_linked(db: Session):
    user = make_user(db)
    session = ChatSession(user=user)
    session.messages.append(Message(question="API가 뭐야?", answer="식당의 주문 창구예요."))
    db.add(session)
    db.commit()

    assert session.title == DEFAULT_SESSION_TITLE
    assert session.created_at is not None
    assert user.sessions == [session]
    assert session.messages[0].session_id == session.id


def test_duplicate_email_rejected(db: Session):
    make_user(db)
    db.add(User(email="user@example.com", password_hash="other"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_session_requires_existing_user(db: Session):
    db.add(ChatSession(user_id=999))
    with pytest.raises(IntegrityError):
        db.commit()


def test_message_requires_existing_session(db: Session):
    db.add(Message(session_id=999, question="q", answer="a"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_user_removes_sessions_and_messages(db: Session):
    user = make_user(db)
    session = ChatSession(user=user, messages=[Message(question="q", answer="a")])
    db.add(session)
    db.commit()

    db.delete(user)
    db.commit()

    assert db.query(ChatSession).count() == 0
    assert db.query(Message).count() == 0


def test_old_database_gets_deleted_at_column():
    from sqlalchemy import text

    from app.db.database import ensure_session_deleted_at

    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE chat_sessions (id INTEGER PRIMARY KEY, user_id INTEGER)"))
    ensure_session_deleted_at(engine)
    ensure_session_deleted_at(engine)  # 두 번 실행해도 안전해야 한다
    columns = {column["name"] for column in inspect(engine).get_columns("chat_sessions")}
    assert "deleted_at" in columns
    engine.dispose()
