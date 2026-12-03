from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import logger
from app.db.database import get_db
from app.db.models import DEFAULT_SESSION_TITLE, ChatSession, Message
from app.schemas.chat import MessageRequest, MessageResponse, SessionResponse
from app.services.ai import generate_answer

router = APIRouter(prefix="/chat/sessions", tags=["chat"])

TITLE_MAX_CHARS = 24  # 화면(static/js/sessions.js)의 제목 길이 규칙과 같게 맞춘다.


def title_from_question(question: str) -> str:
    return question if len(question) <= TITLE_MAX_CHARS else f"{question[:TITLE_MAX_CHARS]}…"


def get_own_session(db: Session, session_id: int, user: CurrentUser) -> ChatSession:
    """본인 세션만 돌려준다. 없는 세션과 남의 세션은 구분하지 않고 404로 응답한다."""
    chat_session = db.scalar(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user.id)
    )
    if chat_session is None:
        logger.warning("session_not_found user_id=%s session_id=%s", user.id, session_id)
        raise AppError(404, "NOT_FOUND", "대화를 찾을 수 없습니다.")
    return chat_session


def recent_history(db: Session, session_id: int) -> list[tuple[str, str]]:
    """AI에 함께 보낼 최근 대화. AI_CONTEXT_TURNS개만 읽어 오래된 것부터 정렬한다."""
    turns = max(get_settings().ai_context_turns, 0)
    if turns == 0:
        return []
    latest = db.scalars(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.id.desc())
        .limit(turns)
    ).all()
    return [(m.question, m.answer) for m in reversed(latest)]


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


@router.post("/{session_id}/messages", response_model=MessageResponse, status_code=201)
async def send_message(
    session_id: int,
    body: MessageRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat_session = get_own_session(db, session_id, user)

    history = recent_history(db, chat_session.id)

    logger.info(
        "ai_call_start user_id=%s session_id=%s history_turns=%s", user.id, session_id, len(history)
    )
    answer = await generate_answer(body.question, history=history)
    logger.info("ai_call_success user_id=%s session_id=%s", user.id, session_id)

    # AI 답변을 받은 뒤에만 저장한다. 실패한 질문은 대화 기록에 남기지 않는다.
    message = Message(session_id=chat_session.id, question=body.question, answer=answer)
    db.add(message)
    if chat_session.title == DEFAULT_SESSION_TITLE:
        # 첫 질문으로 제목을 정해 저장한다. 새로고침해도 목록에 같은 제목이 보인다.
        chat_session.title = title_from_question(body.question)
    db.commit()
    return message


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
