from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.errors import AppError
from app.core.logging import logger
from app.db.database import get_db
from app.db.models import ChatSession, Message
from app.schemas.chat import MessageRequest, MessageResponse, SessionResponse
from app.services.ai import generate_answer

router = APIRouter(prefix="/chat/sessions", tags=["chat"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_own_session(db: Session, session_id: int, user: CurrentUser) -> ChatSession:
    """본인 세션만 돌려준다. 없는 세션과 남의 세션은 구분하지 않고 404로 응답한다."""
    chat_session = db.scalar(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user.id)
    )
    if chat_session is None:
        logger.warning("session_not_found user_id=%s session_id=%s", user.id, session_id)
        raise AppError(404, "NOT_FOUND", "대화를 찾을 수 없습니다.")
    return chat_session


@router.post("", response_model=SessionResponse, status_code=201)
def create_session(
    user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
):
    chat_session = ChatSession(user_id=user.id)
    db.add(chat_session)
    db.commit()
    return chat_session


@router.get("", response_model=list[SessionResponse])
def list_sessions(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """최근에 만든 대화가 위로 오도록 정렬한다."""
    return db.scalars(
        select(ChatSession)
        .where(ChatSession.user_id == user.id)
        .order_by(ChatSession.created_at.desc(), ChatSession.id.desc())
    ).all()


# TODO(C): 메시지 저장·조회를 DB로 교체한다.


@router.post("/{session_id}/messages", response_model=MessageResponse, status_code=201)
async def send_message(
    session_id: int,
    body: MessageRequest,
    user: CurrentUser = Depends(get_current_user),
):
    logger.info("ai_call_start user_id=%s session_id=%s", user.id, session_id)
    answer = await generate_answer(body.question, history=[])
    logger.info("ai_call_success user_id=%s session_id=%s", user.id, session_id)
    return MessageResponse(
        id=1, session_id=session_id, question=body.question, answer=answer, created_at=_now()
    )


@router.get("/{session_id}/messages", response_model=list[MessageResponse])
def list_messages(
    session_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """대화 순서대로(오래된 것부터) 돌려준다."""
    get_own_session(db, session_id, user)
    return db.scalars(
        select(Message).where(Message.session_id == session_id).order_by(Message.id)
    ).all()
