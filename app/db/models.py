"""DB 모델 (C 담당).

TODO(C): app.db.database.Base 를 상속해 아래 3개 테이블을 정의한다.
  users         : id, email(unique), password_hash, created_at
  chat_sessions : id, user_id(FK users), title, created_at
  messages      : id, session_id(FK chat_sessions), question, answer, created_at
"""

from app.db.database import Base  # noqa: F401
